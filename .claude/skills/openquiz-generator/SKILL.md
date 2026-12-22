---
name: openquiz-generator
description: >-
  Use this skill when the user wants to generate quiz questions with answers
  across any subject, educational level (Nursery to PhD, O-Level, A-Level, MBA),
  all four difficulty levels (entry, intermediate, advanced, expert), or export
  ready-to-use PDF and CSV quiz files via OpenQuizForge.
---

# OpenQuizForge Question & Assessment Generator

Use OpenQuizForge MCP tools (`list_supported_taxonomy`, `generate_quiz_questions`, `export_quiz_pdf`, `export_quiz_csv`, `search_question_bank`) or the `openquiz` CLI to produce validated quiz packages and export PDF/CSV files.

## Quick Commands
- Taxonomy: `openquiz taxonomy`
- Generate & Export: `openquiz generate --subject "History / Social Studies" --education-level o_level --difficulty all_four --count 8 --year-start 1701 --year-end 2027 --pdf quiz.pdf --csv quiz.csv`
- Serve REST API: `openquiz serve --host 0.0.0.0 --port 8000`
