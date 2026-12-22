---
name: openquiz-generator
description: >-
  Use this skill in OpenAI Codex to generate quiz questions with answers across
  all four difficulty levels (entry, intermediate, advanced, expert), Nursery
  through PhD (including O-Level and A-Level), and 1701-2027 eras, and export
  ready-to-use PDF and CSV files.
---

# OpenQuizForge Skill for OpenAI Codex

## Setup
1. Install package: `pip install -e .`
2. Add the `[mcp_servers.openquizforge]` block from `integrations/codex/config.toml.snippet` into `~/.codex/config.toml`.

## Workflow
1. Use MCP tools `generate_quiz_questions`, `export_quiz_pdf`, `export_quiz_csv`, and `search_question_bank`, or run `openquiz generate` via shell.
2. Always confirm educational tier (`nursery`..`grade_10`, `o_level`, `a_level`, `intermediate`, `university`, `mba`, `masters`, `phd`), 4-tier difficulty distribution, and 1701–2027 epistemic accuracy.
3. Verify exported `.pdf` and `.csv` files exist on disk before completing.
