"""FastAPI application factory with CORS and OpenAPI 3.1 metadata."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from openquizforge import __version__
from openquizforge.api.routes import router
from openquizforge.config import Settings, get_settings
from openquizforge.engine.assembler import QuizAssembler
from openquizforge.storage.bank import QuestionBankRepository


def create_app(
    *,
    db_path: str | None = None,
    settings: Settings | None = None,
) -> FastAPI:
    """Create and configure a ready-to-use OpenQuizForge FastAPI application."""
    active_settings = settings or get_settings()
    resolved_db = db_path or active_settings.database_path

    app = FastAPI(
        title="OpenQuizForge Open-Source Question Generation API",
        version=__version__,
        description=(
            "MIT-licensed open-source REST API generating curriculum-aligned questions with verified answers "
            "across 35 global subjects (+ unlimited custom topics), Nursery through PhD (including O-Level & A-Level), "
            "all 4 difficulty tiers (entry, intermediate, advanced, expert), and eras from 1701 through 2027, "
            "with instant PDF and CSV export."
        ),
        license_info={"name": "MIT", "url": "https://opensource.org/licenses/MIT"},
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.cors_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.state.settings = active_settings
    app.state.assembler = QuizAssembler(settings=active_settings)
    app.state.bank = QuestionBankRepository(db_path=resolved_db, lazy_init=True)
    app.include_router(router)
    return app


app = create_app()
