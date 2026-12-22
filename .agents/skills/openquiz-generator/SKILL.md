---
name: openquiz-generator
description: >-
  Use this skill when the user wants to generate quiz questions with answers
  across any subject, educational level (Nursery to PhD, O-Level, A-Level, MBA),
  all four difficulty levels (entry, intermediate, advanced, expert), or export
  ready-to-use PDF and CSV quiz files via OpenQuizForge.
---

# OpenQuizForge Question & Assessment Generator

Generate validated global quiz sets (1701–2027) across 35 built-in subjects or arbitrary custom topics, calibrated from Nursery through PhD (including O-Level, A-Level, and MBA) at all 4 difficulty levels (`entry`, `intermediate`, `advanced`, `expert`), and export print-ready PDF and quiz-app-ready CSV files.

## Steps
1. Call MCP tool `list_supported_taxonomy` (or run `openquiz taxonomy`) to inspect available domains and levels.
2. Call `generate_quiz_questions`, `export_quiz_pdf` (`student_quiz`, `answer_key`, or `combined_booklet`), or `export_quiz_csv` (UTF-8 / BOM).
3. Verify generated files exist and report question count, points, and difficulty distribution.
