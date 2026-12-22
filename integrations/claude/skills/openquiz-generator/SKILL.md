---
name: openquiz-generator
description: >-
  Use this skill in Claude AI / Claude Code to generate calibrated quiz questions
  with answers across all four difficulty levels (entry, intermediate, advanced,
  expert), Nursery through PhD (including O-Level and A-Level), and 1701-2027 eras,
  and export ready-to-use PDF and CSV files.
---

# OpenQuizForge Skill for Claude AI / Claude Code

## Prerequisites
Install OpenQuizForge (`pip install -e .`) and ensure `.mcp.json` registers the `openquizforge` MCP server (`python -m openquizforge.mcp_server.server`).

## Usage
1. Call `list_supported_taxonomy` to inspect the 35 built-in subjects, education levels, and 4 difficulty levels.
2. Call `generate_quiz_questions` with `difficulty="all_four"` (or a single tier) and temporal bounds `year_start=1701`, `year_end=2027`.
3. Call `export_quiz_pdf` (`mode="combined_booklet"`, `"student_quiz"`, or `"answer_key"`) and `export_quiz_csv` to create ready-to-use files.
4. Call `search_question_bank` to reuse previously generated questions from SQLite.
