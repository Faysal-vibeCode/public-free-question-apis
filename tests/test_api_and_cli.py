"""TDD tests for SQLite QuestionBankRepository, FastAPI REST API, and openquiz CLI."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from fastapi.testclient import TestClient

from openquizforge.api.app import create_app
from openquizforge.cli import main as cli_main
from openquizforge.storage.bank import QuestionBankRepository


def test_fastapi_health_taxonomy_generate_bank_and_exports(tmp_path: Path):
    db_file = tmp_path / "test_bank.db"
    app = create_app(db_path=str(db_file))
    client = TestClient(app)

    # Health check
    resp_health = client.get("/health")
    assert resp_health.status_code == 200
    health_data = resp_health.json()
    assert health_data["status"] == "ok"
    assert "offline" in health_data["available_providers"]

    # Subjects taxonomy (26 core + 9 expansion = 35 + custom topics)
    resp_subj = client.get("/v1/taxonomy/subjects")
    assert resp_subj.status_code == 200
    subj_data = resp_subj.json()
    assert subj_data["total_subjects"] == 35
    assert subj_data["core_26_count"] == 26
    assert subj_data["expanded_count"] == 9
    assert subj_data["supports_custom_topics"] is True

    # Educational & difficulty levels
    resp_levels = client.get("/v1/taxonomy/levels")
    assert resp_levels.status_code == 200
    levels_data = resp_levels.json()
    edu_codes = {e["code"] for e in levels_data["education_levels"]}
    assert {"nursery", "grade_10", "o_level", "a_level", "intermediate", "university", "mba", "phd"}.issubset(edu_codes)
    diff_codes = [d["code"] for d in levels_data["difficulty_levels"]]
    assert diff_codes == ["entry", "intermediate", "advanced", "expert"]

    # Generate balanced 4-difficulty quiz & persist to SQLite bank
    gen_payload = {
        "subject": "Mathematics",
        "subtopic": "Calculus",
        "education_level": "a_level",
        "difficulty": "all_four",
        "count": 4,
        "year_start": 1701,
        "year_end": 2027,
        "region": "Global",
        "seed": 101,
        "save_to_bank": True,
    }
    resp_gen = client.post("/v1/questions/generate", json=gen_payload)
    assert resp_gen.status_code == 200
    quiz_data = resp_gen.json()
    assert quiz_data["total_questions"] == 4
    assert set(quiz_data["difficulty_summary"].keys()) == {"entry", "intermediate", "advanced", "expert"}

    # Search persisted bank
    resp_bank = client.get("/v1/questions/bank", params={"subject": "Mathematics", "difficulty": "expert"})
    assert resp_bank.status_code == 200
    bank_data = resp_bank.json()
    assert bank_data["total"] >= 1
    assert all(item["difficulty"] == "expert" for item in bank_data["items"])

    # Export CSV via API (from existing quiz or on-the-fly generate request)
    resp_csv = client.post("/v1/export/csv", json=gen_payload)
    assert resp_csv.status_code == 200
    assert "text/csv" in resp_csv.headers["content-type"]
    rows = list(csv.DictReader(io.StringIO(resp_csv.content.decode("utf-8-sig"))))
    assert len(rows) == 4
    assert {r["difficulty"] for r in rows} == {"entry", "intermediate", "advanced", "expert"}

    # Export PDF via API in all three modes
    for mode in ("student_quiz", "answer_key", "combined_booklet"):
        resp_pdf = client.post(
            "/v1/export/pdf",
            json={"mode": mode, "quiz": quiz_data},
        )
        assert resp_pdf.status_code == 200
        assert resp_pdf.headers["content-type"] == "application/pdf"
        assert resp_pdf.content.startswith(b"%PDF-1.")
        assert len(resp_pdf.content) > 1000


def test_question_bank_repository_deduplication_and_filtering(tmp_path: Path):
    repo = QuestionBankRepository(tmp_path / "repo.db")
    app = create_app(db_path=str(tmp_path / "repo.db"))
    client = TestClient(app)

    payload = {
        "subject": "Astronomy",
        "subtopic": "Space Science",
        "education_level": "university",
        "difficulty": "all_four",
        "count": 4,
        "year_start": 2027,
        "year_end": 2027,
        "seed": 7,
    }
    r1 = client.post("/v1/questions/generate", json=payload)
    r2 = client.post("/v1/questions/generate", json=payload)
    assert r1.status_code == 200 and r2.status_code == 200

    # Same seed & content_hash should deduplicate cleanly in SQLite bank
    total, items = repo.search(subject="Astronomy", year_start=2027, year_end=2027)
    assert total == 4
    assert len(items) == 4

    # Alias normalization in bank search & invalid year range 422 on API
    resp_alias = client.get("/v1/questions/bank", params={"education_level": "University"})
    assert resp_alias.status_code == 200
    assert resp_alias.json()["total"] == 4

    resp_bad_years = client.get("/v1/questions/bank", params={"year_start": 2025, "year_end": 2020})
    assert resp_bad_years.status_code == 422

    resp_bad_export = client.post(
        "/v1/export/csv",
        json={"subject": "Mathematics", "difficulty": "bogus", "count": 2},
    )
    assert resp_bad_export.status_code == 422

    # Persistent :memory: SQLite support
    mem_repo = QuestionBankRepository(":memory:")
    try:
        assert mem_repo.count_all() == 0
        from openquizforge.models.schemas import QuizPackage

        mem_repo.save_quiz(QuizPackage.model_validate(r1.json()))
        assert mem_repo.count_all() == 4
    finally:
        mem_repo.close()


def test_cli_generate_and_taxonomy_commands(tmp_path: Path, capsys):
    code_tax = cli_main(["taxonomy"])
    assert code_tax == 0
    out_tax = capsys.readouterr().out
    assert "Mathematics" in out_tax
    assert "a_level" in out_tax

    pdf_out = tmp_path / "physics.pdf"
    csv_out = tmp_path / "physics.csv"
    json_out = tmp_path / "physics.json"
    db_out = tmp_path / "cli.db"

    code_gen = cli_main(
        [
            "generate",
            "--subject",
            "Science",
            "--subtopic",
            "Physics",
            "--education-level",
            "a_level",
            "--difficulty",
            "all_four",
            "--count",
            "4",
            "--year-start",
            "1701",
            "--year-end",
            "2027",
            "--pdf",
            str(pdf_out),
            "--pdf-mode",
            "combined_booklet",
            "--csv",
            str(csv_out),
            "--json",
            str(json_out),
            "--db",
            str(db_out),
        ]
    )
    assert code_gen == 0
    assert pdf_out.exists() and pdf_out.read_bytes().startswith(b"%PDF-1.")
    assert csv_out.exists() and csv_out.stat().st_size > 200
    assert json_out.exists()
    parsed = json.loads(json_out.read_text(encoding="utf-8"))
    assert parsed["total_questions"] == 4
    assert set(parsed["difficulty_summary"].keys()) == {"entry", "intermediate", "advanced", "expert"}
