---
name: openquiz-generator
description: >-
  Use this skill in Google Antigravity when the user wants to generate quiz
  questions with answers across any global subject, educational level (Nursery
  to PhD, O-Level, A-Level, MBA), all four difficulty levels, and 1701-2027 eras,
  exporting ready-to-use PDF and CSV files.
---

# OpenQuizForge Skill for Google Antigravity

## Workflow
1. Call `list_supported_taxonomy` on `openquizforge-mcp` (or run `openquiz taxonomy`) to inspect built-in subjects and levels.
2. Call `generate_quiz_questions` for JSON payloads, `export_quiz_pdf` (`student_quiz`, `answer_key`, or `combined_booklet`) for ready-to-print PDFs, or `export_quiz_csv` for Excel/LMS-ready CSV files.
3. Verify the exported files on disk and summarize question counts, marks, and difficulty balance.
