"""Thread-safe SQLite repository supporting file-backed WAL databases and persistent :memory: banks."""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from openquizforge.models.schemas import QuestionItem, QuizPackage
from openquizforge.taxonomy.difficulty import normalize_difficulty
from openquizforge.taxonomy.education_levels import normalize_education_level


def _escape_like(value: str) -> str:
    """Escape SQLite LIKE metacharacters (\\, %, _)."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class QuestionBankRepository:
    """Persistent SQLite bank supporting deduplication, safe connection closing, and multi-axis filtering."""

    def __init__(self, db_path: str | Path = "openquizforge.db", *, lazy_init: bool = False) -> None:
        self.db_path = str(db_path)
        self._is_memory = self.db_path == ":memory:"
        self._lock = threading.Lock()
        self._mem_conn: sqlite3.Connection | None = None
        self._schema_initialized = False

        if self._is_memory:
            self._mem_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._mem_conn.row_factory = sqlite3.Row
            self._ensure_schema()
        elif not lazy_init:
            self._ensure_schema()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a properly managed SQLite connection that always closes on exit for file DBs."""
        if self._is_memory:
            with self._lock:
                assert self._mem_conn is not None
                yield self._mem_conn
            return

        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA busy_timeout=15000")
            yield conn
        finally:
            conn.close()

    def _ensure_schema(self) -> None:
        if self._schema_initialized:
            return
        with self._connection() as conn:
            if not self._is_memory:
                conn.execute("PRAGMA journal_mode=WAL")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS questions (
                    content_hash TEXT PRIMARY KEY,
                    question_id TEXT NOT NULL,
                    quiz_id TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    subtopic TEXT NOT NULL,
                    education_level TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    question_type TEXT NOT NULL,
                    region TEXT NOT NULL,
                    language TEXT NOT NULL,
                    focus_year INTEGER NOT NULL,
                    epistemic_status TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_q_subject_diff ON questions(subject, difficulty, education_level)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_q_year ON questions(focus_year)"
            )
            conn.commit()
        self._schema_initialized = True

    def close(self) -> None:
        """Close the persistent in-memory connection when finished."""
        if self._mem_conn is not None:
            with self._lock:
                self._mem_conn.close()
                self._mem_conn = None

    def save_quiz(self, quiz: QuizPackage) -> int:
        """Persist all unique questions from a QuizPackage; returns number inserted."""
        self._ensure_schema()
        now_iso = datetime.now(UTC).isoformat()
        inserted = 0
        with self._connection() as conn:
            for q in quiz.questions:
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO questions (
                        content_hash, question_id, quiz_id, subject, subtopic,
                        education_level, difficulty, question_type, region,
                        language, focus_year, epistemic_status, payload_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        q.content_hash,
                        q.id,
                        quiz.quiz_id,
                        q.subject,
                        q.subtopic,
                        q.education_level.value,
                        q.difficulty.value,
                        q.question_type.value,
                        q.region,
                        q.language,
                        q.time_period.focus_year,
                        q.time_period.epistemic_status.value,
                        q.model_dump_json(),
                        now_iso,
                    ),
                )
                if cur.rowcount:
                    inserted += 1
            conn.commit()
        return inserted

    def search(
        self,
        *,
        subject: str | None = None,
        subtopic: str | None = None,
        education_level: str | None = None,
        difficulty: str | None = None,
        question_type: str | None = None,
        region: str | None = None,
        language: str | None = None,
        year_start: int | None = None,
        year_end: int | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[int, list[QuestionItem]]:
        """Query stored questions with optional filters, alias normalization, and pagination."""
        if not self._is_memory and not Path(self.db_path).exists():
            return 0, []
        self._ensure_schema()

        clauses: list[str] = []
        params: list[Any] = []

        if subject:
            clauses.append("LOWER(subject) LIKE LOWER(?) ESCAPE '\\'")
            params.append(f"%{_escape_like(subject.strip())}%")
        if subtopic:
            clauses.append("LOWER(subtopic) LIKE LOWER(?) ESCAPE '\\'")
            params.append(f"%{_escape_like(subtopic.strip())}%")
        if education_level:
            try:
                norm_edu = normalize_education_level(education_level).value
            except ValueError:
                norm_edu = education_level.strip()
            clauses.append("LOWER(education_level) = LOWER(?)")
            params.append(norm_edu)
        if difficulty:
            try:
                norm_diff = normalize_difficulty(difficulty).value
            except ValueError:
                norm_diff = difficulty.strip()
            clauses.append("LOWER(difficulty) = LOWER(?)")
            params.append(norm_diff)
        if question_type:
            clauses.append("LOWER(question_type) = LOWER(?)")
            params.append(question_type.strip())
        if region:
            clauses.append("LOWER(region) LIKE LOWER(?) ESCAPE '\\'")
            params.append(f"%{_escape_like(region.strip())}%")
        if language:
            clauses.append("LOWER(language) = LOWER(?)")
            params.append(language.strip())
        if year_start is not None:
            clauses.append("focus_year >= ?")
            params.append(year_start)
        if year_end is not None:
            clauses.append("focus_year <= ?")
            params.append(year_end)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)

        with self._connection() as conn:
            total = int(
                conn.execute(
                    f"SELECT COUNT(*) AS cnt FROM questions {where_sql}",
                    params,
                ).fetchone()["cnt"]
            )
            rows = conn.execute(
                f"""
                SELECT payload_json FROM questions
                {where_sql}
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                [*params, safe_limit, safe_offset],
            ).fetchall()

        items = [QuestionItem.model_validate_json(row["payload_json"]) for row in rows]
        return total, items

    def count_all(self) -> int:
        if not self._is_memory and not Path(self.db_path).exists():
            return 0
        self._ensure_schema()
        with self._connection() as conn:
            return int(conn.execute("SELECT COUNT(*) AS cnt FROM questions").fetchone()["cnt"])
