"""Automated quality verification, epistemic checks, and deduplication for generated questions."""

from __future__ import annotations

import hashlib
import re

from openquizforge.models.schemas import EpistemicStatus, QuestionItem, QuestionType


class QuestionValidationError(ValueError):
    """Raised when a generated question violates structural, answer, or epistemic invariants."""


def compute_content_hash(
    question_text: str,
    subject: str,
    subtopic: str,
    education_level: str,
    difficulty: str,
) -> str:
    """Compute a normalized SHA-256 prefix hash for deduplication."""
    normalized = re.sub(r"\s+", " ", question_text.strip().lower())
    payload = f"{normalized}|{subject.lower()}|{subtopic.lower()}|{education_level.lower()}|{difficulty.lower()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def validate_question_item(item: QuestionItem) -> QuestionItem:
    """Verify structural integrity, option uniqueness, answer pointers, and temporal epistemic honesty."""
    if not item.question_text.strip():
        raise QuestionValidationError("question_text must be non-empty.")
    if not item.explanation.strip():
        raise QuestionValidationError("explanation must be non-empty.")

    # Epistemic truthfulness check against focus_year
    year = item.time_period.focus_year
    status = item.time_period.epistemic_status
    if year <= 2024 and status != EpistemicStatus.HISTORICAL_VERIFIED:
        raise QuestionValidationError(
            f"Invalid epistemic_status '{status.value}' for historical year {year}; expected historical_verified."
        )
    if year in (2025, 2026) and status != EpistemicStatus.CONTEMPORARY_VERIFIED:
        raise QuestionValidationError(
            f"Invalid epistemic_status '{status.value}' for year {year}; expected contemporary_verified."
        )
    if year == 2027 and status not in {
        EpistemicStatus.SCHEDULED_2027,
        EpistemicStatus.ANALYTICAL_PROJECTION_2027,
    }:
        raise QuestionValidationError(
            f"Invalid epistemic_status '{status.value}' for 2027; must be scheduled_2027 or analytical_projection_2027."
        )

    # Question-type specific option & answer integrity
    if item.question_type in {QuestionType.MCQ_SINGLE, QuestionType.MCQ_MULTI}:
        if len(item.options) < 4:
            raise QuestionValidationError(
                f"{item.question_type.value} requires at least 4 options; got {len(item.options)}."
            )
        seen_labels: set[str] = set()
        seen_texts: set[str] = set()
        for opt in item.options:
            lbl = opt.label.strip().upper()
            txt = re.sub(r"\s+", " ", opt.text.strip().lower())
            if lbl in seen_labels:
                raise QuestionValidationError(f"Found duplicate option label '{lbl}'.")
            if txt in seen_texts:
                raise QuestionValidationError(f"Found duplicate option text '{opt.text}'.")
            seen_labels.add(lbl)
            seen_texts.add(txt)

        if item.question_type == QuestionType.MCQ_SINGLE:
            ans = item.correct_answer.strip().upper()
            if ans not in seen_labels:
                raise QuestionValidationError(
                    f"correct_answer '{item.correct_answer}' does not match any option label {sorted(seen_labels)}."
                )
        else:
            parts = [p.strip().upper() for p in item.correct_answer.split(",") if p.strip()]
            if len(parts) < 2 or not set(parts).issubset(seen_labels):
                raise QuestionValidationError(
                    f"mcq_multi correct_answer '{item.correct_answer}' must reference >=2 valid labels."
                )

    elif item.question_type == QuestionType.TRUE_FALSE:
        labels = {o.label.strip().upper() for o in item.options}
        if len(item.options) != 2 or item.correct_answer.strip().upper() not in labels:
            raise QuestionValidationError(
                "true_false requires exactly 2 options and a matching correct_answer label."
            )

    return item


def deduplicate_questions(items: list[QuestionItem]) -> list[QuestionItem]:
    """Return questions preserving order while removing duplicate content_hash entries."""
    seen: set[str] = set()
    unique: list[QuestionItem] = []
    for item in items:
        if item.content_hash not in seen:
            seen.add(item.content_hash)
            unique.append(item)
    return unique
