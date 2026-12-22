# Plan: OpenQuizForge

Build an open-source, MIT-licensed Python question-generation ecosystem (`openquizforge`) supporting 35 global subjects (+ arbitrary custom topics), educational tiers from Nursery through PhD (including O-Level and A-Level), all 4 difficulty levels, 18th-century through 2027 temporal grounding, PDF/CSV exports, a FastAPI REST API, an MCP server, and native plugins/skills for Claude Code, Codex, and Antigravity.

## Scope

- **In**:
  - 35 global subjects (26 core + 9 incorporated expansion domains) + custom world topics.
  - Educational levels: Nursery, Kindergarten, Grades 1–10, O-Level, A-Level, Intermediate/HSC, University, MBA, Master's, PhD.
  - 4 difficulty tiers (`entry`, `intermediate`, `advanced`, `expert`) + `all_four` balanced batch distribution.
  - Temporal range `1700–2027` with strict epistemic status classification.
  - Hybrid generation engine (SymPy symbolic + curated domain bank + async OpenAI/Ollama/Anthropic/Gemini adapters) + validator + assembler.
  - Ready-to-use PDF (`student_quiz`, `answer_key`, `combined_booklet`) and CSV (UTF-8 / BOM) exporters.
  - SQLite question bank, FastAPI REST API, CLI (`openquiz`), FastMCP server (`openquiz-mcp`), and native plugins/skills for Claude, Codex, and Antigravity.
  - Full TDD test suite (`pytest`), generated showcase examples, and independent code review (`docs/REVIEWS.md`).
- **Out**:
  - Standalone frontend SPA UI.
  - Hard dependency on paid LLM API keys for local execution or tests.

## Action Items

- [x] Initialize git repository, virtual environment (`.venv`), `pyproject.toml`, `LICENSE`, and `config.py`.
- [x] Implement and test taxonomy (`subjects.py`, `education_levels.py`, `difficulty.py`, `temporal.py`) and Pydantic v2 `schemas.py`.
- [x] Implement and test hybrid question engine (`symbolic_engine.py`, `knowledge_bank.py`, `prompt_builder.py`, `llm_providers.py`, `validator.py`, `assembler.py`).
- [x] Implement and test `csv_exporter.py` and `pdf_exporter.py` (ReportLab with Unicode TTF fallback and XML escaping).
- [x] Implement and test SQLite `bank.py`, FastAPI REST API (`app.py`, `routes.py`), and `cli.py`.
- [x] Implement and test `mcp_server/server.py`, native Claude/Codex/Antigravity plugins & `SKILL.md` bundles, `Dockerfile`, `docker-compose.yml`, and `README.md`.
- [x] Generate showcase exports in `examples/`, run independent peer review (`docs/REVIEWS.md`), resolve actionable findings, and verify full test suite passes.
