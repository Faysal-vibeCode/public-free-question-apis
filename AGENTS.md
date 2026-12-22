# OpenQuizForge — Universal Agent Instructions (Codex & Antigravity)

OpenQuizForge is an open-source Python question-generation API, hybrid symbolic/LLM engine, PDF/CSV exporter, and FastMCP server covering:
- **35 built-in subjects** (26 core school subjects + 9 global/advanced domains) + unlimited `custom_topic` world subjects.
- **Educational tiers**: `nursery`, `kindergarten`, `grade_1`..`grade_10`, `o_level`, `a_level`, `intermediate`, `university`, `mba`, `masters`, `phd`.
- **4 difficulty levels**: `entry`, `intermediate`, `advanced`, `expert` (or `all_four` for balanced sets).
- **Temporal span**: 18th century (`1701`) through `2027` with verified epistemic tags (`historical_verified`, `contemporary_verified`, `scheduled_2027`, `analytical_projection_2027`).

## Key Entry Points
- REST API: `openquizforge.api.app:app` (`openquiz serve`)
- CLI: `openquiz generate ... --pdf <file> --csv <file> --json <file>`
- MCP Server: `python -m openquizforge.mcp_server.server` (tools: `list_supported_taxonomy`, `generate_quiz_questions`, `export_quiz_pdf`, `export_quiz_csv`, `search_question_bank`)
- Tests: `pytest -v` (follow strict TDD and verify all tests pass before finishing edits)

## Git & GitHub Auto-Push Policy
- Remote `origin`: `https://github.com/Faysal-vibeCode/public-free-question-apis.git`
- Whenever you build a feature, fix a bug, update docs, or make any verified change in this repository:
  1. Run `.\.venv\Scripts\python.exe -m pytest -v -W default` to verify all tests pass.
  2. Stage the intended changes (`git add`), create a clear conventional commit (`git commit -m "..."`), and immediately push to GitHub (`origin`) on the active branch (clearing `GIT_ASKPASS` / `VSCODE_GIT_ASKPASS_*` or running `.\scripts\sync-github.ps1`).
  3. Never leave completed, verified work unpushed unless the user explicitly asks to hold off or GitHub authentication fails (in which case report the error immediately).
