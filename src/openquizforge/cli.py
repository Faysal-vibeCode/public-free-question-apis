"""Command-line interface (`openquiz`) for generating quizzes, exporting PDF/CSV, and running the API."""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Sequence
from pathlib import Path

import uvicorn

from openquizforge.config import get_settings
from openquizforge.engine.assembler import QuizAssembler
from openquizforge.exporters.csv_exporter import export_quiz_to_csv_file
from openquizforge.exporters.pdf_exporter import export_quiz_to_pdf_file
from openquizforge.models.schemas import GenerateQuizRequest, PDFExportMode, QuestionType
from openquizforge.storage.bank import QuestionBankRepository
from openquizforge.taxonomy.difficulty import DIFFICULTY_PROFILES, DifficultyLevel
from openquizforge.taxonomy.education_levels import EDUCATION_PROFILES, EducationLevel
from openquizforge.taxonomy.subjects import ALL_SUBJECTS


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="openquiz",
        description="OpenQuizForge — Open-source global quiz generator, PDF/CSV exporter, and REST API server.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # taxonomy
    subparsers.add_parser("taxonomy", help="Print supported subjects, educational levels, and difficulty tiers.")

    # generate
    gen = subparsers.add_parser("generate", help="Generate questions and export to JSON, CSV, and/or PDF.")
    gen.add_argument("--subject", required=True, help="Subject name, slug, or any custom world topic.")
    gen.add_argument("--subtopic", default=None, help="Optional subtopic within the subject.")
    gen.add_argument("--custom-topic", default=None, help="Optional specialized global or local focus.")
    gen.add_argument("--education-level", default="university", help="nursery..grade_10, o_level, a_level, intermediate, university, mba, masters, phd.")
    gen.add_argument("--difficulty", default="all_four", help="entry, intermediate, advanced, expert, or all_four.")
    gen.add_argument("--question-types", default="mcq_single", help="Comma-separated question types.")
    gen.add_argument("--count", type=int, default=4, help="Number of questions to generate (1-100).")
    gen.add_argument("--year-start", type=int, default=1701, help="Start year (1700-2027).")
    gen.add_argument("--year-end", type=int, default=2027, help="End year (1700-2027).")
    gen.add_argument("--region", default="Global", help="Country or cultural region context.")
    gen.add_argument("--language", default="en", help="ISO language code (default: en).")
    gen.add_argument("--provider", default="auto", help="auto, offline, openai, ollama, anthropic, gemini.")
    gen.add_argument("--seed", type=int, default=None, help="Optional deterministic random seed.")
    gen.add_argument("--title", default=None, help="Optional custom quiz title.")
    gen.add_argument("--pdf", default=None, help="Output path for ready-to-use PDF export.")
    gen.add_argument(
        "--pdf-mode",
        default=PDFExportMode.COMBINED_BOOKLET.value,
        choices=[m.value for m in PDFExportMode],
        help="PDF layout mode.",
    )
    gen.add_argument("--csv", default=None, help="Output path for ready-to-use CSV export.")
    gen.add_argument("--json", default=None, help="Output path for JSON QuizPackage export.")
    gen.add_argument("--db", default=None, help="Optional SQLite question bank path.")
    gen.add_argument("--no-save", action="store_true", help="Do not persist generated questions to SQLite.")

    # serve
    srv = subparsers.add_parser("serve", help="Run the OpenQuizForge FastAPI REST server.")
    srv.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    srv.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000).")
    srv.add_argument("--db", default=None, help="Optional SQLite database path.")

    return parser


def _cmd_taxonomy() -> int:
    print(f"=== Built-in Subjects ({len(ALL_SUBJECTS)} total: 26 core + 9 expansion; unlimited custom topics) ===")
    for idx, subj in enumerate(ALL_SUBJECTS, start=1):
        tag = "CORE" if subj.is_core_26 else "EXT "
        print(f"{idx:2d}. [{tag}] {subj.name} ({subj.slug}): {', '.join(subj.subtopics)}")
    print("\n=== Educational Levels ===")
    for lvl in EducationLevel:
        prof = EDUCATION_PROFILES[lvl]
        print(f"  - {lvl.value:<14} : {prof.label} ({prof.band})")
    print("\n=== Difficulty Levels (or 'all_four') ===")
    for diff in DifficultyLevel:
        prof = DIFFICULTY_PROFILES[diff]
        print(f"  - {diff.value:<14} : {prof.label} — Bloom: {prof.bloom_level}")
    return 0


def _cmd_generate(args: argparse.Namespace) -> int:
    q_types = [QuestionType(p.strip()) for p in args.question_types.split(",") if p.strip()]
    req = GenerateQuizRequest(
        subject=args.subject,
        subtopic=args.subtopic,
        custom_topic=args.custom_topic,
        education_level=args.education_level,
        difficulty=args.difficulty,
        question_types=q_types,
        count=args.count,
        year_start=args.year_start,
        year_end=args.year_end,
        region=args.region,
        language=args.language,
        provider=args.provider,
        seed=args.seed,
        save_to_bank=not args.no_save,
        title=args.title,
    )
    settings = get_settings()
    assembler = QuizAssembler(settings=settings)
    quiz = asyncio.run(assembler.generate_quiz(req))

    if not args.no_save:
        repo = QuestionBankRepository(args.db or settings.database_path)
        repo.save_quiz(quiz)

    if args.json:
        out_json = Path(args.json)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(quiz.model_dump_json(indent=2), encoding="utf-8")
        print(f"Wrote JSON: {out_json}")

    if args.csv:
        out_csv = export_quiz_to_csv_file(quiz, args.csv)
        print(f"Wrote CSV:  {out_csv}")

    if args.pdf:
        out_pdf = export_quiz_to_pdf_file(quiz, args.pdf, mode=PDFExportMode(args.pdf_mode))
        print(f"Wrote PDF:  {out_pdf} (mode={args.pdf_mode})")

    if not (args.json or args.csv or args.pdf):
        print(quiz.model_dump_json(indent=2))
    else:
        print(
            f"Generated {quiz.total_questions} questions ({quiz.total_points} pts, "
            f"difficulties={quiz.difficulty_summary}, provider={quiz.provider_used})."
        )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "taxonomy":
        return _cmd_taxonomy()
    if args.command == "generate":
        return _cmd_generate(args)
    if args.command == "serve":
        from openquizforge.api.app import create_app

        app = create_app(db_path=args.db)
        uvicorn.run(app, host=args.host, port=args.port)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
