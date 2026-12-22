"""RFC 4180 UTF-8 / Excel-safe CSV exporter with formula-injection neutralization."""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from typing import Any

from openquizforge.models.schemas import QuizPackage

CSV_COLUMNS: tuple[str, ...] = (
    "question_id",
    "quiz_id",
    "subject",
    "subtopic",
    "education_level",
    "difficulty",
    "bloom_level",
    "question_type",
    "year_or_range",
    "focus_year",
    "epistemic_status",
    "region",
    "language",
    "question_text",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "option_e",
    "correct_answer",
    "canonical_answer_text",
    "explanation",
    "points",
    "estimated_time_seconds",
    "tags",
)

_FORMULA_PREFIX_CHARS = ("=", "+", "@", "\t", "\r")
_PURE_NEGATIVE_NUMBER_RE = re.compile(r"^-\d+(?:\.\d+)?$")


def _sanitize_csv_cell(value: Any, *, sanitize_formulas: bool = True) -> Any:
    """Neutralize spreadsheet formula-injection prefixes while keeping pure negative numbers intact."""
    if not sanitize_formulas or not isinstance(value, str) or not value:
        return value
    if value.startswith(_FORMULA_PREFIX_CHARS):
        return "'" + value
    if value.startswith("-") and not _PURE_NEGATIVE_NUMBER_RE.match(value.strip()):
        return "'" + value
    return value


def export_quiz_to_csv_bytes(
    quiz: QuizPackage,
    *,
    include_bom: bool = True,
    sanitize_formulas: bool = True,
) -> bytes:
    """Serialize a QuizPackage into RFC 4180 CSV bytes (UTF-8 with optional Excel BOM)."""
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(
        buffer,
        fieldnames=list(CSV_COLUMNS),
        quoting=csv.QUOTE_MINIMAL,
        lineterminator="\r\n",
    )
    writer.writeheader()

    for q in quiz.questions:
        opt_map = {opt.label.strip().upper(): opt.text for opt in q.options}
        raw_row = {
            "question_id": q.id,
            "quiz_id": quiz.quiz_id,
            "subject": q.subject,
            "subtopic": q.subtopic,
            "education_level": q.education_level.value,
            "difficulty": q.difficulty.value,
            "bloom_level": q.bloom_level,
            "question_type": q.question_type.value,
            "year_or_range": q.time_period.year_or_range,
            "focus_year": q.time_period.focus_year,
            "epistemic_status": q.time_period.epistemic_status.value,
            "region": q.region,
            "language": q.language,
            "question_text": q.question_text,
            "option_a": opt_map.get("A", ""),
            "option_b": opt_map.get("B", ""),
            "option_c": opt_map.get("C", ""),
            "option_d": opt_map.get("D", ""),
            "option_e": opt_map.get("E", ""),
            "correct_answer": q.correct_answer,
            "canonical_answer_text": q.canonical_answer_text,
            "explanation": q.explanation,
            "points": q.points,
            "estimated_time_seconds": q.estimated_time_seconds,
            "tags": ";".join(q.tags),
        }
        writer.writerow(
            {
                key: _sanitize_csv_cell(val, sanitize_formulas=sanitize_formulas)
                for key, val in raw_row.items()
            }
        )

    encoding = "utf-8-sig" if include_bom else "utf-8"
    return buffer.getvalue().encode(encoding)


def export_quiz_to_csv_file(
    quiz: QuizPackage,
    output_path: str | Path,
    *,
    include_bom: bool = True,
    sanitize_formulas: bool = True,
) -> Path:
    """Write a QuizPackage to a ready-to-use CSV file on disk."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(
        export_quiz_to_csv_bytes(
            quiz,
            include_bom=include_bom,
            sanitize_formulas=sanitize_formulas,
        )
    )
    return target
