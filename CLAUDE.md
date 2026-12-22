# OpenQuizForge — Claude Code Project Instructions

OpenQuizForge is an MIT-licensed open-source Python platform for generating curriculum-aligned quiz questions (complete with verified answers and explanations) across 35 built-in global subjects plus arbitrary custom topics, Nursery through PhD (including O-Level and A-Level), all 4 difficulty tiers (`entry`, `intermediate`, `advanced`, `expert`), and eras from 1701 through 2027, with ready-to-use PDF and CSV exports.

## Development Commands
- Run tests: `.venv/Scripts/python -m pytest -v` (Windows) or `.venv/bin/python -m pytest -v` (macOS/Linux)
- Start REST API: `openquiz serve --host 127.0.0.1 --port 8000`
- Generate PDF & CSV via CLI: `openquiz generate --subject "Mathematics" --subtopic "Calculus" --education-level a_level --difficulty all_four --count 8 --pdf quiz.pdf --csv quiz.csv`
- Start MCP Server: `openquiz-mcp` (or `python -m openquizforge.mcp_server.server`)

## Invariants
- Never emit unescaped `<`, `>`, or `&` directly into ReportLab `Paragraph(...)` strings; always use `_esc(...)` in `pdf_exporter.py`.
- Always enforce epistemic tagging for 2027 (`scheduled_2027` or `analytical_projection_2027`, never `historical_verified`).
- Maintain full offline zero-key execution compatibility (`provider="auto"` falls back cleanly to `offline_hybrid`).

## Git & GitHub Auto-Push Policy
- Remote `origin`: `https://github.com/Faysal-vibeCode/public-free-question-apis.git`
- After completing and verifying (`pytest -v -W default`) any build, feature, or code change, immediately stage intended changes, commit with a conventional commit message, and push to `origin` (`.\scripts\sync-github.ps1` or `git push -u origin HEAD` with `GIT_ASKPASS` unset).
