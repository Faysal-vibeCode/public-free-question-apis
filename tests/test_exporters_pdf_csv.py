"""TDD tests for RFC 4180 CSV and ReportLab Unicode PDF exporters."""

from __future__ import annotations

import csv
import io
from datetime import UTC, datetime
from pathlib import Path

from openquizforge.exporters.csv_exporter import (
    CSV_COLUMNS,
    export_quiz_to_csv_bytes,
    export_quiz_to_csv_file,
)
from openquizforge.exporters.pdf_exporter import (
    export_quiz_to_pdf_bytes,
    export_quiz_to_pdf_file,
)
from openquizforge.models.schemas import (
    EpistemicStatus,
    OptionItem,
    PDFExportMode,
    QuestionItem,
    QuestionType,
    QuizPackage,
    TimePeriodMeta,
)
from openquizforge.taxonomy.difficulty import DifficultyLevel
from openquizforge.taxonomy.education_levels import EducationLevel


def _make_tricky_unicode_and_xml_quiz() -> QuizPackage:
    q1 = QuestionItem(
        id="q-xml-1",
        content_hash="hash_xml_0001",
        subject="Business & Economics",
        subtopic="Accounting & Logic",
        education_level=EducationLevel.A_LEVEL,
        difficulty=DifficultyLevel.ADVANCED,
        bloom_level="Analyze & Evaluate",
        question_type=QuestionType.MCQ_SINGLE,
        region="Global",
        language="en",
        time_period=TimePeriodMeta(
            year_or_range="1701-2027",
            focus_year=2027,
            epistemic_status=EpistemicStatus.ANALYTICAL_PROJECTION_2027,
        ),
        question_text="Given inequality x < 5 & y > 2 inside <div>markup</div> and Chinese 中文 / Greek Ω / French café:",
        options=[
            OptionItem(label="A", text="x < 5 & y > 2 holds (Ω = 42)"),
            OptionItem(label="B", text="x >= 5 only", misconception_note="Flipped inequality sign < to >="),
            OptionItem(label="C", text="<html> tag breaks parser", misconception_note="Unescaped XML token"),
            OptionItem(label="D", text="Zero solution ∫ dx", misconception_note="Misapplied integral"),
        ],
        correct_answer="A",
        canonical_answer_text="x < 5 & y > 2 holds (Ω = 42)",
        explanation="Checks both XML escaping (&, <, >) and Unicode glyphs (中文, Ω, é, ∫) cleanly.",
        points=4,
        estimated_time_seconds=120,
        tags=["xml_safety", "unicode", "a_level"],
    )
    q2 = QuestionItem(
        id="q-open-2",
        content_hash="hash_open_0002",
        subject="Business & Economics",
        subtopic="Entrepreneurship",
        education_level=EducationLevel.MBA,
        difficulty=DifficultyLevel.EXPERT,
        bloom_level="Evaluate & Create",
        question_type=QuestionType.CASE_STUDY,
        region="Asia-Pacific",
        language="en",
        time_period=TimePeriodMeta(
            year_or_range="1701-2027",
            focus_year=2026,
            epistemic_status=EpistemicStatus.CONTEMPORARY_VERIFIED,
        ),
        question_text="Evaluate R&D capital allocation when NPV > 0 & WACC < 8%.",
        options=[],
        correct_answer="Prioritize positive-NPV R&D options with staged milestones",
        canonical_answer_text="Prioritize positive-NPV R&D options with staged milestones",
        explanation="Staged real-options funding preserves upside while capping downside risk.",
        points=6,
        estimated_time_seconds=180,
        tags=["mba", "npv"],
    )
    return QuizPackage(
        quiz_id="quiz-export-test",
        title="Business & Economics — Unicode & XML Edge-Case Quiz",
        created_at=datetime.now(UTC),
        subject="Business & Economics",
        subtopic="Accounting & Logic",
        education_level=EducationLevel.A_LEVEL,
        difficulty_summary={"advanced": 1, "expert": 1},
        year_range="1701-2027",
        region="Global",
        language="en",
        total_questions=2,
        total_points=10,
        estimated_duration_minutes=5,
        provider_used="offline_hybrid",
        questions=[q1, q2],
    )


def test_csv_exporter_utf8_and_bom_preserves_columns_and_unicode(tmp_path: Path):
    quiz = _make_tricky_unicode_and_xml_quiz()

    bom_bytes = export_quiz_to_csv_bytes(quiz, include_bom=True)
    assert bom_bytes.startswith(b"\xef\xbb\xbf")

    plain_bytes = export_quiz_to_csv_bytes(quiz, include_bom=False)
    assert not plain_bytes.startswith(b"\xef\xbb\xbf")

    reader = csv.DictReader(io.StringIO(plain_bytes.decode("utf-8")))
    assert reader.fieldnames == list(CSV_COLUMNS)
    rows = list(reader)
    assert len(rows) == 2
    assert rows[0]["subject"] == "Business & Economics"
    assert "中文" in rows[0]["question_text"]
    assert "Ω" in rows[0]["option_a"]
    assert "x < 5 & y > 2" in rows[0]["canonical_answer_text"]
    assert rows[0]["epistemic_status"] == "analytical_projection_2027"
    assert rows[1]["option_a"] == ""
    assert rows[1]["correct_answer"] == "Prioritize positive-NPV R&D options with staged milestones"

    out_csv = tmp_path / "quiz.csv"
    written = export_quiz_to_csv_file(quiz, out_csv, include_bom=True)
    assert written == out_csv
    assert out_csv.exists()
    assert out_csv.stat().st_size > 200


def test_pdf_exporter_all_three_modes_and_xml_unicode_safety(tmp_path: Path):
    quiz = _make_tricky_unicode_and_xml_quiz()

    for mode in PDFExportMode:
        pdf_bytes = export_quiz_to_pdf_bytes(quiz, mode=mode)
        assert pdf_bytes.startswith(b"%PDF-1.")
        assert len(pdf_bytes) > 1000

        out_pdf = tmp_path / f"quiz_{mode.value}.pdf"
        written = export_quiz_to_pdf_file(quiz, out_pdf, mode=mode)
        assert written == out_pdf
        assert out_pdf.exists()
        assert out_pdf.read_bytes().startswith(b"%PDF-1.")

    # Combined booklet should be larger than student_quiz alone because it includes both quiz + answer key
    student_bytes = export_quiz_to_pdf_bytes(quiz, mode=PDFExportMode.STUDENT_QUIZ)
    combined_bytes = export_quiz_to_pdf_bytes(quiz, mode=PDFExportMode.COMBINED_BOOKLET)
    assert len(combined_bytes) > len(student_bytes)


def test_csv_formula_injection_neutralization_and_pdf_bold_font_family():
    from reportlab.lib.fonts import tt2ps

    from openquizforge.exporters.csv_exporter import _sanitize_csv_cell
    from openquizforge.exporters.pdf_exporter import _ensure_unicode_fonts

    assert _sanitize_csv_cell("=CMD|' /C calc'!A0") == "'=CMD|' /C calc'!A0"
    assert _sanitize_csv_cell("+SUM(1,2)") == "'+SUM(1,2)"
    assert _sanitize_csv_cell("@risk") == "'@risk"
    assert _sanitize_csv_cell("-cmd()") == "'-cmd()"
    # Pure negative numeric answers remain clean
    assert _sanitize_csv_cell("-42") == "-42"
    assert _sanitize_csv_cell("-3.5") == "-3.5"

    reg_font, bold_font = _ensure_unicode_fonts()
    if reg_font == "QuizUnicode" and bold_font == "QuizUnicodeBold":
        assert tt2ps("QuizUnicode", 1, 0) == "QuizUnicodeBold"
