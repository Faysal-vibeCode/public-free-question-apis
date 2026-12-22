"""Ready-to-print ReportLab PDF exporter with Unicode TTF registration and XML-safe escaping."""

from __future__ import annotations

import html
import io
import os
import re
import threading
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from openquizforge.models.schemas import PDFExportMode, QuestionItem, QuizPackage
from openquizforge.taxonomy.difficulty import DIFFICULTY_PROFILES
from openquizforge.taxonomy.education_levels import EDUCATION_PROFILES

_FONT_REGULAR = "Helvetica"
_FONT_BOLD = "Helvetica-Bold"
_FONTS_INITIALIZED = False
_FONT_LOCK = threading.Lock()
_XML_ILLEGAL_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

_UNICODE_FONT_CANDIDATES: tuple[tuple[str, str], ...] = (
    # Windows
    (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
    (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf"),
    # Linux (Debian/Ubuntu/Alpine)
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    # macOS
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
)


def _ensure_unicode_fonts() -> tuple[str, str]:
    """Register cross-platform Unicode TrueType fonts & bold family once under a thread lock."""
    global _FONT_REGULAR, _FONT_BOLD, _FONTS_INITIALIZED
    if _FONTS_INITIALIZED:
        return _FONT_REGULAR, _FONT_BOLD

    with _FONT_LOCK:
        if _FONTS_INITIALIZED:
            return _FONT_REGULAR, _FONT_BOLD

        candidates: list[tuple[str, str]] = []
        env_font = os.environ.get("OPENQUIZ_PDF_FONT_PATH")
        if env_font:
            candidates.append((env_font, env_font))
        candidates.extend(_UNICODE_FONT_CANDIDATES)

        for reg_path, bold_path in candidates:
            reg_file = Path(reg_path)
            bold_file = Path(bold_path)
            if reg_file.exists():
                try:
                    pdfmetrics.registerFont(TTFont("QuizUnicode", str(reg_file)))
                    if bold_file.exists() and bold_file != reg_file:
                        pdfmetrics.registerFont(TTFont("QuizUnicodeBold", str(bold_file)))
                        bold_name = "QuizUnicodeBold"
                    else:
                        bold_name = "QuizUnicode"
                    pdfmetrics.registerFontFamily(
                        "QuizUnicode",
                        normal="QuizUnicode",
                        bold=bold_name,
                        italic="QuizUnicode",
                        boldItalic=bold_name,
                    )
                    _FONT_REGULAR = "QuizUnicode"
                    _FONT_BOLD = bold_name
                    break
                except Exception:
                    continue

        _FONTS_INITIALIZED = True
    return _FONT_REGULAR, _FONT_BOLD


def _esc(text: Any) -> str:
    """Strip illegal XML control chars, escape &, <, >, and preserve line breaks for ReportLab."""
    cleaned = _XML_ILLEGAL_CTRL_RE.sub("", str(text))
    escaped = html.escape(cleaned, quote=False)
    return escaped.replace("\r\n", "<br/>").replace("\r", "<br/>").replace("\n", "<br/>")


def _build_styles() -> dict[str, ParagraphStyle]:
    reg_font, bold_font = _ensure_unicode_fonts()
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "OQFTitle",
            parent=base["Title"],
            fontName=bold_font,
            fontSize=17,
            leading=22,
            textColor=colors.HexColor("#0F172A"),
            spaceAfter=6,
        ),
        "section": ParagraphStyle(
            "OQFSection",
            parent=base["Heading2"],
            fontName=bold_font,
            fontSize=13,
            leading=17,
            textColor=colors.HexColor("#1E3A8A"),
            spaceBefore=8,
            spaceAfter=6,
        ),
        "meta": ParagraphStyle(
            "OQFMeta",
            parent=base["Normal"],
            fontName=reg_font,
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#334155"),
        ),
        "q_header": ParagraphStyle(
            "OQFQHeader",
            parent=base["Normal"],
            fontName=bold_font,
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#0F172A"),
            spaceBefore=6,
            spaceAfter=3,
            keepWithNext=True,
        ),
        "q_stem": ParagraphStyle(
            "OQFQStem",
            parent=base["Normal"],
            fontName=reg_font,
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#111827"),
            spaceAfter=4,
            keepWithNext=True,
        ),
        "option": ParagraphStyle(
            "OQFOption",
            parent=base["Normal"],
            fontName=reg_font,
            fontSize=9.5,
            leading=13,
            leftIndent=16,
            textColor=colors.HexColor("#1F2937"),
            spaceAfter=2,
        ),
        "answer": ParagraphStyle(
            "OQFAnswer",
            parent=base["Normal"],
            fontName=bold_font,
            fontSize=9.5,
            leading=13,
            leftIndent=10,
            textColor=colors.HexColor("#065F46"),
            spaceAfter=3,
        ),
        "explanation": ParagraphStyle(
            "OQFExplanation",
            parent=base["Normal"],
            fontName=reg_font,
            fontSize=9,
            leading=13,
            leftIndent=10,
            textColor=colors.HexColor("#374151"),
            spaceAfter=4,
        ),
        "misconception": ParagraphStyle(
            "OQFMisconception",
            parent=base["Normal"],
            fontName=reg_font,
            fontSize=8.5,
            leading=12,
            leftIndent=18,
            textColor=colors.HexColor("#6B7280"),
            spaceAfter=2,
        ),
    }


def _add_page_footer(canvas: Any, doc: Any) -> None:
    reg_font, _ = _ensure_unicode_fonts()
    canvas.saveState()
    canvas.setFont(reg_font, 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(18 * mm, 12 * mm, "Generated by OpenQuizForge (MIT Open-Source Assessment Engine)")
    canvas.drawRightString(A4[0] - 18 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


def _build_metadata_table(quiz: QuizPackage, styles: dict[str, ParagraphStyle], subtitle: str) -> Table:
    edu_label = EDUCATION_PROFILES[quiz.education_level].label
    diff_str = ", ".join(f"{k}: {v}" for k, v in quiz.difficulty_summary.items())
    rows = [
        [
            Paragraph(f"<b>Document:</b> {_esc(subtitle)}", styles["meta"]),
            Paragraph(f"<b>Subject:</b> {_esc(quiz.subject)} ({_esc(quiz.subtopic)})", styles["meta"]),
        ],
        [
            Paragraph(f"<b>Education Level:</b> {_esc(edu_label)}", styles["meta"]),
            Paragraph(f"<b>Difficulty Mix:</b> {_esc(diff_str)}", styles["meta"]),
        ],
        [
            Paragraph(f"<b>Temporal Range:</b> {_esc(quiz.year_range)}", styles["meta"]),
            Paragraph(f"<b>Region / Language:</b> {_esc(quiz.region)} / {_esc(quiz.language)}", styles["meta"]),
        ],
        [
            Paragraph(f"<b>Questions / Total Marks:</b> {quiz.total_questions} Qs / {quiz.total_points} pts", styles["meta"]),
            Paragraph(f"<b>Est. Duration:</b> {quiz.estimated_duration_minutes} mins | <b>Quiz ID:</b> {_esc(quiz.quiz_id[:12])}", styles["meta"]),
        ],
    ]
    tbl = Table(rows, colWidths=[87 * mm, 87 * mm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#CBD5E1")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return tbl


def _append_student_questions(
    story: list[Any],
    quiz: QuizPackage,
    styles: dict[str, ParagraphStyle],
) -> None:
    story.append(Paragraph(_esc(quiz.title), styles["title"]))
    story.append(_build_metadata_table(quiz, styles, "Student Examination / Quiz Paper"))
    story.append(Spacer(1, 5 * mm))
    story.append(
        Paragraph(
            "<b>Student Name:</b> ____________________________________ &nbsp;&nbsp; <b>Date:</b> __________________",
            styles["meta"],
        )
    )
    story.append(Spacer(1, 3 * mm))
    story.append(HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#CBD5E1")))
    story.append(Spacer(1, 3 * mm))

    for idx, q in enumerate(quiz.questions, start=1):
        _append_student_question_block(story, idx, q, styles)


def _append_student_question_block(
    story: list[Any],
    index: int,
    q: QuestionItem,
    styles: dict[str, ParagraphStyle],
) -> None:
    diff_label = DIFFICULTY_PROFILES[q.difficulty].label
    header = (
        f"Question {index} &nbsp; "
        f"[{_esc(diff_label)} | {_esc(q.question_type.value)} | {q.points} pts | Era: {q.time_period.focus_year}]"
    )
    story.append(Paragraph(header, styles["q_header"]))
    story.append(Paragraph(_esc(q.question_text), styles["q_stem"]))

    if q.options:
        for opt in q.options:
            story.append(
                Paragraph(f"<b>{_esc(opt.label)}.</b> {_esc(opt.text)}", styles["option"])
            )
    else:
        story.append(Spacer(1, 2 * mm))
        for _ in range(3):
            story.append(
                Paragraph(
                    "________________________________________________________________________________",
                    styles["option"],
                )
            )
    story.append(Spacer(1, 3.5 * mm))


def _append_answer_key(
    story: list[Any],
    quiz: QuizPackage,
    styles: dict[str, ParagraphStyle],
    *,
    standalone: bool,
) -> None:
    if standalone:
        story.append(Paragraph(_esc(quiz.title), styles["title"]))
        story.append(_build_metadata_table(quiz, styles, "Instructor Answer Key & Worked Solutions"))
    else:
        story.append(Paragraph("Instructor Answer Key & Worked Solutions", styles["section"]))
    story.append(Spacer(1, 3 * mm))
    story.append(HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#94A3B8")))
    story.append(Spacer(1, 3 * mm))

    for idx, q in enumerate(quiz.questions, start=1):
        diff_label = DIFFICULTY_PROFILES[q.difficulty].label
        story.append(
            Paragraph(
                f"Solution {index_label(idx)} — {_esc(diff_label)} ({_esc(q.bloom_level)}) | "
                f"Epistemic Tag: {_esc(q.time_period.epistemic_status.value)}",
                styles["q_header"],
            )
        )
        story.append(
            Paragraph(
                f"Correct Answer: {_esc(q.correct_answer)} ({_esc(q.canonical_answer_text)})",
                styles["answer"],
            )
        )
        story.append(
            Paragraph(
                f"<b>Worked Explanation / Rubric:</b> {_esc(q.explanation)}",
                styles["explanation"],
            )
        )
        misconceptions = [
            f"{opt.label}: {opt.misconception_note}"
            for opt in q.options
            if opt.misconception_note
        ]
        if misconceptions:
            story.append(
                Paragraph(
                    f"<b>Distractor Misconceptions:</b> {_esc(' | '.join(misconceptions))}",
                    styles["misconception"],
                )
            )
        story.append(Spacer(1, 2.5 * mm))


def index_label(idx: int) -> str:
    return f"Q{idx}"


def export_quiz_to_pdf_bytes(
    quiz: QuizPackage,
    *,
    mode: PDFExportMode = PDFExportMode.COMBINED_BOOKLET,
) -> bytes:
    """Render a QuizPackage into print-ready PDF bytes in student_quiz, answer_key, or combined_booklet mode."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title=quiz.title,
        author="OpenQuizForge",
    )
    styles = _build_styles()
    story: list[Any] = []

    if mode == PDFExportMode.STUDENT_QUIZ:
        _append_student_questions(story, quiz, styles)
    elif mode == PDFExportMode.ANSWER_KEY:
        _append_answer_key(story, quiz, styles, standalone=True)
    else:
        _append_student_questions(story, quiz, styles)
        story.append(PageBreak())
        _append_answer_key(story, quiz, styles, standalone=False)

    doc.build(story, onFirstPage=_add_page_footer, onLaterPages=_add_page_footer)
    return buffer.getvalue()


def export_quiz_to_pdf_file(
    quiz: QuizPackage,
    output_path: str | Path,
    *,
    mode: PDFExportMode = PDFExportMode.COMBINED_BOOKLET,
) -> Path:
    """Write a ready-to-use PDF file to disk."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(export_quiz_to_pdf_bytes(quiz, mode=mode))
    return target
