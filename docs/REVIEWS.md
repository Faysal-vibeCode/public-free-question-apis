# OpenQuizForge Peer Review & Remediation Log

- **Review Date**: 2026-12-22
- **Reviewer**: `code-reviewer` subagent (preflight checked local `coderabbit.exe`, which was unauthenticated, then performed a full source-grounded line-by-line + empirical runtime audit under Python 3.15.3)
- **Status**: All **7 HIGH**, **8 MEDIUM**, and **4 LOW** actionable findings resolved and covered by regression tests.

## Summary of Resolutions

### HIGH Severity
- **H1 (MCP Path Traversal & Arbitrary File Write)**: Added `_resolve_confined_path` and `_resolve_db_path` in `src/openquizforge/mcp_server/server.py` confining MCP export/DB paths to `OPENQUIZ_EXPORT_BASE_DIR` (default CWD), enforcing `.pdf`/`.csv`/`.db` suffixes, and preventing `search_question_bank` from creating missing DB files.
- **H2 (Hardcoded Absolute Local Path in Antigravity Config)**: Replaced local Windows user path in `.agents/plugins/openquizforge/mcp_config.json` with portable `"command": "openquiz-mcp", "args": []`.
- **H3 (CSV Formula Injection)**: Added `_sanitize_csv_cell` in `src/openquizforge/exporters/csv_exporter.py` neutralizing `=`, `+`, `@`, `\t`, `\r`, and non-numeric `-` prefixes while preserving pure negative numbers (`-42`, `-3.5`).
- **H4 (Gemini API Key in Query String)**: Switched Gemini adapter in `src/openquizforge/engine/llm_providers.py` to send `x-goog-api-key` via HTTP header and upgraded API keys in `Settings` to Pydantic `SecretStr`.
- **H5 (ReportLab Inline `<b>` Non-Bold Rendering)**: Added `pdfmetrics.registerFontFamily("QuizUnicode", ...)` in `src/openquizforge/exporters/pdf_exporter.py` so bold markup renders genuinely bold.
- **H6 (Unhandled 500s on `/v1/export/csv` & `/v1/export/pdf`)**: Validated `difficulty`, `provider`, and XOR `PDFExportRequest` in `schemas.py`; extracted shared `_generate_and_persist` in `routes.py` translating validation errors to 422 and upstream HTTP errors to 502 without credential leakage; removed `assert`.
- **H7 (`QuestionBankRepository(":memory:")` Table Crash)**: Implemented persistent locked connection + `close()` for `:memory:` SQLite repositories.

### MEDIUM Severity
- **M1 (Python 3.15 SQLite `ResourceWarning`s)**: Switched file-backed DB operations to deterministic closing context managers + WAL mode (`0 ResourceWarning`s under `pytest -W default`).
- **M2 (PDF Concurrency, Control Chars, Orphan Headers & Custom Fonts)**: Added `_FONT_LOCK`, stripped XML 1.0 illegal control characters, preserved line breaks (`<br/>`), added `keepWithNext=True`, and added `OPENQUIZ_PDF_FONT_PATH`.
- **M3 (Import-Time DB Side Effect)**: Added `lazy_init=True` in `api/app.py` and deferred `create_app` import to `openquiz serve` in `cli.py`.
- **M4 (Defensive LLM Response Parsing)**: Added non-greedy fence + brace-bounded JSON extraction, defensive provider envelope checks, and null-safe field validation.
- **M5 (Symbolic Math Engine Edge Cases)**: Fixed duplicate distractor, fractional truncation, cross-process deterministic `rng.choice` for True/False, and `is_scheduled_event=False` for synthetic math items.
- **M6 (Curated Knowledge Bank Temporal Filtering & Prefixes)**: Filtered facts by requested temporal window first and preserved epistemic/case prefixes across all question types.
- **M7 (Plugin Manifest Schema Hygiene)**: Standardized Antigravity `plugin.json` `"author"` to `{"name": "OpenQuizForge Contributors"}` and added self-contained `integrations/claude/.mcp.json`.
- **M8 (CORS, `SecretStr` & Container Hardening)**: Added configurable `OPENQUIZ_CORS_ORIGINS`, `SecretStr` API keys, non-root `appuser` + `HEALTHCHECK` in `Dockerfile`.

### LOW Severity
- **L1**: Migrated all 5 enums to `enum.StrEnum`; updated `pyproject.toml` to `setuptools>=77.0.3` and Python 3.14/3.15 classifiers.
- **L2**: Standardized `.mcp.json` on `openquiz-mcp`. Kept `.agents/skills/openquiz-generator/SKILL.md` for Codex auto-discovery alongside `.agents/plugins/openquizforge/` (Antigravity cleanly deduplicates/prioritizes duplicate workspace skill names).
- **L3**: Escaped SQLite `LIKE` wildcards (`ESCAPE '\'`), normalized education/difficulty filter aliases, validated `year_start <= year_end` on `/v1/questions/bank`, and converted MCP `search_question_bank` to `async def`.
- **L4**: Enforced lower-bound year check in `classify_epistemic_status`, validated `total_questions == len(questions)`, used immutable `tuple[str, ...]` for `SubjectDefinition.subtopics`, deduplicated symbolic tags, fixed dynamic year bounds in `prompt_builder.py`, and checked off `docs/PLAN.md`.

---

## Latest Python 3.15.3 & PowerShell 7.7.1 (`pwsh`) Recheck (2026-12-22)

- **Python Runtime & Dependencies**:
  - Verified host and `.venv` run latest stable **Python `3.15.3`** with **`pip 26.3.1`**.
  - Upgraded `mcp` from `1.30.0` (v1) to latest **`mcp 2.4.0`** (v2) and migrated `src/openquizforge/mcp_server/server.py` to official `mcp.server.MCPServer` (with v1 `FastMCP` fallback).
  - Added **`httpx2 2.18.1`** to dev dependencies, eliminating the last `StarletteDeprecationWarning` (`21 passed, 0 warnings`).
  - Verified `pip check` reports zero broken requirements; all direct dependencies are at latest PyPI releases (only transitive `mpmath 1.3.0` is intentionally constrained by `sympy 1.14.0`'s `<1.4` spec).
  - Modernized Python 3.15 stdlib idioms (`datetime.UTC`, `collections.abc.Sequence`, `collections.abc.Iterator`) and upgraded `Dockerfile` base image from `python:3.12-slim` to `ARG PYTHON_TAG=3.15-slim`.
- **Shell Runtime & Cross-Shell Tooling**:
  - Installed SHA256-verified latest **PowerShell `7.7.1` (`Core`, `pwsh.exe`)** alongside Windows PowerShell `5.1`.
  - Added strict-mode cross-shell launchers (`scripts/openquiz.ps1` and `scripts/openquiz.sh`) and updated `README.md` with native PowerShell 7 (`pwsh`) and Bash/Zsh blocks.
  - Executed full verification directly inside `pwsh 7.7.1`: `pytest -v -W default` (**21 passed, 0 warnings**), live PhD/2027 AI PDF (`80,254 bytes`, `%PDF-1.`) + CSV (`5,972 bytes`) export via `scripts/openquiz.ps1`, and confirmed zero stray root `openquizforge.db` creation.
