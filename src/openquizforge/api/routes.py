"""REST API route handlers for taxonomy, question generation, bank search, and PDF/CSV export."""

from __future__ import annotations

import asyncio
import re
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException, Query, Request, Response

from openquizforge import __version__
from openquizforge.engine.validator import QuestionValidationError, validate_question_item
from openquizforge.exporters.csv_exporter import export_quiz_to_csv_bytes
from openquizforge.exporters.pdf_exporter import export_quiz_to_pdf_bytes
from openquizforge.models.schemas import (
    GenerateQuizRequest,
    PDFExportRequest,
    QuestionType,
    QuizPackage,
)
from openquizforge.taxonomy.difficulty import DIFFICULTY_PROFILES, DifficultyLevel
from openquizforge.taxonomy.education_levels import EDUCATION_PROFILES, EducationLevel
from openquizforge.taxonomy.subjects import (
    ALL_SUBJECTS,
    CORE_26_SUBJECTS,
    EXPANSION_9_SUBJECTS,
)
from openquizforge.taxonomy.temporal import MAX_SUPPORTED_YEAR, MIN_SUPPORTED_YEAR

router = APIRouter()


def _safe_filename(prefix: str, ext: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", prefix).strip("_").lower() or "openquizforge"
    return f"{slug[:60]}.{ext}"


async def _generate_and_persist(
    payload: GenerateQuizRequest,
    request: Request,
) -> QuizPackage:
    """Shared generation helper translating domain validation and upstream HTTP errors safely."""
    assembler = request.app.state.assembler
    repo = request.app.state.bank
    try:
        quiz = await assembler.generate_quiz(payload)
    except (ValueError, QuestionValidationError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail="Upstream LLM provider request failed.",
        ) from exc

    if payload.save_to_bank:
        await asyncio.to_thread(repo.save_quiz, quiz)
    return quiz


def _validate_posted_quiz(quiz: QuizPackage) -> QuizPackage:
    try:
        for item in quiz.questions:
            validate_question_item(item)
    except QuestionValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return quiz


@router.get("/health", tags=["System"])
async def health_check(request: Request) -> dict[str, Any]:
    """Return service health, version, configured LLM/offline providers, and question bank count."""
    settings = request.app.state.settings
    repo = request.app.state.bank
    bank_count = await asyncio.to_thread(repo.count_all)
    return {
        "status": "ok",
        "service": "OpenQuizForge",
        "version": __version__,
        "available_providers": settings.available_providers(),
        "question_bank_count": bank_count,
    }


@router.get("/v1/taxonomy/subjects", tags=["Taxonomy"])
async def list_subjects() -> dict[str, Any]:
    """List all 35 built-in global subjects (26 core + 9 expansion) and custom topic support."""
    return {
        "total_subjects": len(ALL_SUBJECTS),
        "core_26_count": len(CORE_26_SUBJECTS),
        "expanded_count": len(EXPANSION_9_SUBJECTS),
        "supports_custom_topics": True,
        "subjects": [
            {
                "slug": s.slug,
                "name": s.name,
                "subtopics": list(s.subtopics),
                "is_core_26": s.is_core_26,
                "aliases": list(s.aliases),
                "description": s.description,
            }
            for s in ALL_SUBJECTS
        ],
    }


@router.get("/v1/taxonomy/levels", tags=["Taxonomy"])
async def list_levels() -> dict[str, Any]:
    """List all educational levels (Nursery through PhD, O/A-Level), 4 difficulties, and temporal range."""
    return {
        "education_levels": [
            {
                "code": level.value,
                "label": EDUCATION_PROFILES[level].label,
                "band": EDUCATION_PROFILES[level].band,
                "age_or_stage": EDUCATION_PROFILES[level].age_or_stage,
                "command_verbs": list(EDUCATION_PROFILES[level].command_verbs),
            }
            for level in EducationLevel
        ],
        "difficulty_levels": [
            {
                "code": diff.value,
                "label": DIFFICULTY_PROFILES[diff].label,
                "bloom_level": DIFFICULTY_PROFILES[diff].bloom_level,
                "cognitive_focus": DIFFICULTY_PROFILES[diff].cognitive_focus,
            }
            for diff in DifficultyLevel
        ],
        "question_types": [qt.value for qt in QuestionType],
        "temporal_bounds": {
            "min_year": MIN_SUPPORTED_YEAR,
            "max_year": MAX_SUPPORTED_YEAR,
        },
    }


@router.post("/v1/questions/generate", response_model=QuizPackage, tags=["Generation"])
async def generate_questions(payload: GenerateQuizRequest, request: Request) -> QuizPackage:
    """Generate a validated QuizPackage calibrated across subject, level, difficulty, and era."""
    return await _generate_and_persist(payload, request)


@router.get("/v1/questions/bank", tags=["Question Bank"])
async def search_bank(
    request: Request,
    subject: str | None = Query(default=None),
    subtopic: str | None = Query(default=None),
    education_level: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    question_type: str | None = Query(default=None),
    region: str | None = Query(default=None),
    language: str | None = Query(default=None),
    year_start: int | None = Query(default=None, ge=MIN_SUPPORTED_YEAR, le=MAX_SUPPORTED_YEAR),
    year_end: int | None = Query(default=None, ge=MIN_SUPPORTED_YEAR, le=MAX_SUPPORTED_YEAR),
    limit: int = Query(default=20, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    """Search and paginate stored open-source questions from the SQLite question bank."""
    if year_start is not None and year_end is not None and year_start > year_end:
        raise HTTPException(
            status_code=422,
            detail=f"year_start ({year_start}) cannot be greater than year_end ({year_end}).",
        )

    repo = request.app.state.bank
    total, items = await asyncio.to_thread(
        repo.search,
        subject=subject,
        subtopic=subtopic,
        education_level=education_level,
        difficulty=difficulty,
        question_type=question_type,
        region=region,
        language=language,
        year_start=year_start,
        year_end=year_end,
        limit=limit,
        offset=offset,
    )
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": [item.model_dump(mode="json") for item in items],
    }


@router.post("/v1/export/csv", tags=["Exports"])
async def export_csv(
    payload: QuizPackage | GenerateQuizRequest,
    request: Request,
    include_bom: bool = Query(default=True, description="Include UTF-8 BOM for Microsoft Excel compatibility."),
) -> Response:
    """Export a provided QuizPackage or generate one on-the-fly directly into a downloadable CSV file."""
    if isinstance(payload, GenerateQuizRequest):
        quiz = await _generate_and_persist(payload, request)
    else:
        quiz = _validate_posted_quiz(payload)

    csv_bytes = export_quiz_to_csv_bytes(quiz, include_bom=include_bom)
    filename = _safe_filename(f"{quiz.subject}_{quiz.education_level.value}_quiz", "csv")
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/v1/export/pdf", tags=["Exports"])
async def export_pdf(payload: PDFExportRequest, request: Request) -> Response:
    """Export a provided QuizPackage or generate one on-the-fly directly into a ready-to-print PDF."""
    if payload.quiz is not None:
        quiz = _validate_posted_quiz(payload.quiz)
    elif payload.generate_request is not None:
        quiz = await _generate_and_persist(payload.generate_request, request)
    else:
        raise HTTPException(status_code=422, detail="Either 'quiz' or 'generate_request' is required.")

    pdf_bytes = await asyncio.to_thread(export_quiz_to_pdf_bytes, quiz, mode=payload.mode)
    filename = _safe_filename(
        f"{quiz.subject}_{quiz.education_level.value}_{payload.mode.value}",
        "pdf",
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
