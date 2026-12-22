"""MCP SDK v2 server exposing OpenQuizForge question generation and confined PDF/CSV export tools."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Any

try:
    from mcp.server import MCPServer
except ImportError:  # pragma: no cover - backwards compatibility with MCP SDK v1
    from mcp.server.fastmcp import FastMCP as MCPServer  # type: ignore[assignment,no-redef]

from openquizforge.config import get_settings
from openquizforge.engine.assembler import QuizAssembler
from openquizforge.exporters.csv_exporter import export_quiz_to_csv_file
from openquizforge.exporters.pdf_exporter import export_quiz_to_pdf_file
from openquizforge.models.schemas import GenerateQuizRequest, PDFExportMode, QuestionType
from openquizforge.storage.bank import QuestionBankRepository
from openquizforge.taxonomy.difficulty import DifficultyLevel
from openquizforge.taxonomy.education_levels import EducationLevel
from openquizforge.taxonomy.subjects import (
    ALL_SUBJECTS,
    CORE_26_SUBJECTS,
    EXPANSION_9_SUBJECTS,
)

mcp = MCPServer("openquizforge")


def _allowed_root() -> Path:
    """Return the confined root directory for MCP file exports and database paths."""
    env_dir = os.environ.get("OPENQUIZ_EXPORT_BASE_DIR") or get_settings().export_base_dir
    return Path(env_dir).resolve() if env_dir else Path.cwd().resolve()


def _resolve_confined_path(raw_path: str, *, expected_suffix: str) -> Path:
    """Resolve raw_path strictly within _allowed_root() and validate its file extension."""
    root = _allowed_root()
    candidate = Path(raw_path)
    resolved = (root / candidate).resolve() if not candidate.is_absolute() else candidate.resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(
            f"Path '{raw_path}' escapes allowed base directory '{root}'. "
            "Configure OPENQUIZ_EXPORT_BASE_DIR to allow another directory."
        )
    if resolved.suffix.lower() != expected_suffix.lower():
        raise ValueError(f"Output path '{raw_path}' must end with '{expected_suffix}'.")
    return resolved


def _resolve_db_path(db_path: str | None) -> str:
    """Resolve and confine optional caller db_path; defaults to configured settings.database_path."""
    if not db_path:
        return get_settings().database_path
    if db_path == ":memory:":
        return ":memory:"
    root = _allowed_root()
    candidate = Path(db_path)
    resolved = (root / candidate).resolve() if not candidate.is_absolute() else candidate.resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(
            f"Database path '{db_path}' escapes allowed base directory '{root}'."
        )
    if resolved.suffix.lower() not in {".db", ".sqlite", ".sqlite3"}:
        raise ValueError("Database path must use a .db, .sqlite, or .sqlite3 suffix.")
    return str(resolved)


@mcp.tool()
def list_supported_taxonomy() -> dict[str, Any]:
    """List all 35 built-in global subjects, educational levels (Nursery-PhD, O/A-Level), 4 difficulties, and question types."""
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
            }
            for s in ALL_SUBJECTS
        ],
        "education_levels": [level.value for level in EducationLevel],
        "difficulty_levels": [diff.value for diff in DifficultyLevel],
        "question_types": [qt.value for qt in QuestionType],
        "year_range_supported": "1700-2027",
    }


@mcp.tool()
async def generate_quiz_questions(
    subject: str,
    count: int = 4,
    subtopic: str | None = None,
    custom_topic: str | None = None,
    education_level: str = "university",
    difficulty: str = "all_four",
    question_type: str = "mcq_single",
    year_start: int = 1701,
    year_end: int = 2027,
    region: str = "Global",
    language: str = "en",
    provider: str = "auto",
    seed: int | None = None,
    save_to_bank: bool = True,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Generate calibrated quiz questions complete with verified answers and worked explanations."""
    q_types = [QuestionType(p.strip()) for p in question_type.split(",") if p.strip()]
    req = GenerateQuizRequest(
        subject=subject,
        subtopic=subtopic,
        custom_topic=custom_topic,
        education_level=education_level,
        difficulty=difficulty,
        question_types=q_types,
        count=count,
        year_start=year_start,
        year_end=year_end,
        region=region,
        language=language,
        provider=provider,
        seed=seed,
        save_to_bank=save_to_bank,
    )
    settings = get_settings()
    assembler = QuizAssembler(settings=settings)
    quiz = await assembler.generate_quiz(req)
    if save_to_bank:
        safe_db = _resolve_db_path(db_path)
        repo = QuestionBankRepository(safe_db)
        await asyncio.to_thread(repo.save_quiz, quiz)
    return quiz.model_dump(mode="json")


@mcp.tool()
async def export_quiz_pdf(
    output_path: str,
    subject: str,
    mode: str = "combined_booklet",
    count: int = 4,
    subtopic: str | None = None,
    custom_topic: str | None = None,
    education_level: str = "university",
    difficulty: str = "all_four",
    question_type: str = "mcq_single",
    year_start: int = 1701,
    year_end: int = 2027,
    region: str = "Global",
    language: str = "en",
    provider: str = "auto",
    seed: int | None = None,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Generate questions and export a ready-to-print PDF file within the confined export directory."""
    safe_pdf = _resolve_confined_path(output_path, expected_suffix=".pdf")
    safe_db = _resolve_db_path(db_path)

    q_types = [QuestionType(p.strip()) for p in question_type.split(",") if p.strip()]
    req = GenerateQuizRequest(
        subject=subject,
        subtopic=subtopic,
        custom_topic=custom_topic,
        education_level=education_level,
        difficulty=difficulty,
        question_types=q_types,
        count=count,
        year_start=year_start,
        year_end=year_end,
        region=region,
        language=language,
        provider=provider,
        seed=seed,
    )
    settings = get_settings()
    assembler = QuizAssembler(settings=settings)
    quiz = await assembler.generate_quiz(req)
    repo = QuestionBankRepository(safe_db)
    await asyncio.to_thread(repo.save_quiz, quiz)

    pdf_mode = PDFExportMode(mode)
    target = await asyncio.to_thread(export_quiz_to_pdf_file, quiz, safe_pdf, mode=pdf_mode)
    return {
        "path": str(target.resolve()),
        "bytes_written": target.stat().st_size,
        "mode": pdf_mode.value,
        "quiz_id": quiz.quiz_id,
        "question_count": quiz.total_questions,
        "difficulty_summary": quiz.difficulty_summary,
    }


@mcp.tool()
async def export_quiz_csv(
    output_path: str,
    subject: str,
    count: int = 4,
    subtopic: str | None = None,
    custom_topic: str | None = None,
    education_level: str = "university",
    difficulty: str = "all_four",
    question_type: str = "mcq_single",
    year_start: int = 1701,
    year_end: int = 2027,
    region: str = "Global",
    language: str = "en",
    provider: str = "auto",
    seed: int | None = None,
    include_bom: bool = True,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Generate questions and export a ready-to-import UTF-8/Excel CSV file within the confined export directory."""
    safe_csv = _resolve_confined_path(output_path, expected_suffix=".csv")
    safe_db = _resolve_db_path(db_path)

    q_types = [QuestionType(p.strip()) for p in question_type.split(",") if p.strip()]
    req = GenerateQuizRequest(
        subject=subject,
        subtopic=subtopic,
        custom_topic=custom_topic,
        education_level=education_level,
        difficulty=difficulty,
        question_types=q_types,
        count=count,
        year_start=year_start,
        year_end=year_end,
        region=region,
        language=language,
        provider=provider,
        seed=seed,
    )
    settings = get_settings()
    assembler = QuizAssembler(settings=settings)
    quiz = await assembler.generate_quiz(req)
    repo = QuestionBankRepository(safe_db)
    await asyncio.to_thread(repo.save_quiz, quiz)

    target = await asyncio.to_thread(export_quiz_to_csv_file, quiz, safe_csv, include_bom=include_bom)
    return {
        "path": str(target.resolve()),
        "bytes_written": target.stat().st_size,
        "quiz_id": quiz.quiz_id,
        "question_count": quiz.total_questions,
        "difficulty_summary": quiz.difficulty_summary,
    }


@mcp.tool()
async def search_question_bank(
    subject: str | None = None,
    subtopic: str | None = None,
    education_level: str | None = None,
    difficulty: str | None = None,
    region: str | None = None,
    limit: int = 20,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Search previously generated open-source questions saved in the local SQLite question bank."""
    safe_db = _resolve_db_path(db_path)
    if safe_db != ":memory:" and not Path(safe_db).exists():
        return {"total": 0, "items": []}

    repo = QuestionBankRepository(safe_db, lazy_init=True)
    total, items = await asyncio.to_thread(
        repo.search,
        subject=subject,
        subtopic=subtopic,
        education_level=education_level,
        difficulty=difficulty,
        region=region,
        limit=limit,
    )
    return {
        "total": total,
        "items": [item.model_dump(mode="json") for item in items],
    }


def main() -> None:
    """Run the OpenQuizForge FastMCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
