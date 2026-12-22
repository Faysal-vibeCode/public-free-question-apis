"""TDD tests for FastMCP server tools and Claude, Codex, and Antigravity plugin/skill manifests."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from openquizforge.mcp_server.server import (
    export_quiz_csv,
    export_quiz_pdf,
    generate_quiz_questions,
    list_supported_taxonomy,
    mcp,
    search_question_bank,
)

REPO_ROOT = Path(__file__).resolve().parent.parent

VALID_ANTIGRAVITY_PLUGIN_KEYS = {
    "name",
    "displayName",
    "version",
    "description",
    "logo",
    "suggestedPrompts",
    "author",
    "homepage",
    "repository",
    "disabled",
}

VALID_ANTIGRAVITY_MCP_SERVER_KEYS = {
    "command",
    "args",
    "env",
    "cwd",
    "url",
    "headers",
    "disabled",
    "variables",
}


@pytest.mark.asyncio
async def test_mcp_server_exposes_all_five_tools_and_exports_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setenv("OPENQUIZ_EXPORT_BASE_DIR", str(tmp_path))
    assert mcp.name == "openquizforge"

    tax = list_supported_taxonomy()
    assert tax["total_subjects"] == 35
    assert tax["core_26_count"] == 26
    assert tax["expanded_count"] == 9
    assert "a_level" in tax["education_levels"]
    assert "phd" in tax["education_levels"]
    assert tax["difficulty_levels"] == ["entry", "intermediate", "advanced", "expert"]

    db_path = str(tmp_path / "mcp_bank.db")
    generated = await generate_quiz_questions(
        subject="History / Social Studies",
        subtopic="World History",
        count=4,
        education_level="o_level",
        difficulty="all_four",
        year_start=1701,
        year_end=1900,
        seed=11,
        db_path=db_path,
    )
    assert generated["total_questions"] == 4
    assert set(generated["difficulty_summary"].keys()) == {"entry", "intermediate", "advanced", "expert"}

    bank_res = await search_question_bank(subject="History", difficulty="advanced", db_path=db_path)
    assert bank_res["total"] >= 1

    pdf_path = tmp_path / "mcp_quiz.pdf"
    pdf_meta = await export_quiz_pdf(
        output_path=str(pdf_path),
        subject="Astronomy",
        subtopic="Space Science",
        mode="combined_booklet",
        count=4,
        education_level="university",
        difficulty="all_four",
        year_start=2027,
        year_end=2027,
        db_path=db_path,
    )
    assert pdf_path.exists()
    assert pdf_path.read_bytes().startswith(b"%PDF-1.")
    assert pdf_meta["question_count"] == 4
    assert pdf_meta["bytes_written"] > 1000

    csv_path = tmp_path / "mcp_quiz.csv"
    csv_meta = await export_quiz_csv(
        output_path=str(csv_path),
        subject="Mathematics",
        subtopic="Algebra",
        count=4,
        education_level="a_level",
        difficulty="all_four",
        db_path=db_path,
    )
    assert csv_path.exists()
    assert csv_meta["question_count"] == 4
    assert csv_meta["bytes_written"] > 200


@pytest.mark.asyncio
async def test_mcp_rejects_path_traversal_and_missing_db_stays_uncreated(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setenv("OPENQUIZ_EXPORT_BASE_DIR", str(tmp_path))

    with pytest.raises(ValueError, match="escapes allowed base directory"):
        await export_quiz_pdf(output_path="../../evil.pdf", subject="Mathematics")

    with pytest.raises(ValueError, match="must end with '.pdf'"):
        await export_quiz_pdf(output_path="evil.txt", subject="Mathematics")

    with pytest.raises(ValueError, match="escapes allowed base directory"):
        await export_quiz_csv(output_path="../../evil.csv", subject="Mathematics")

    missing_db = tmp_path / "nonexistent.db"
    res = await search_question_bank(subject="Science", db_path=str(missing_db))
    assert res == {"total": 0, "items": []}
    assert not missing_db.exists()


def _assert_valid_skill_md(skill_path: Path) -> None:
    assert skill_path.exists(), f"Missing SKILL.md at {skill_path}"
    content = skill_path.read_text(encoding="utf-8")
    assert content.startswith("---\n"), f"{skill_path} must start with YAML frontmatter"
    match = re.match(r"^---\n(.*?)\n---\n", content, flags=re.DOTALL)
    assert match is not None, f"{skill_path} has malformed YAML frontmatter"
    fm = match.group(1)
    assert "name: openquiz-generator" in fm
    assert "description:" in fm
    assert skill_path.parent.name == "openquiz-generator"


def test_antigravity_claude_and_codex_plugins_and_skills_valid():
    # 1. Antigravity workspace plugin + portable integration plugin
    for plugin_root in [
        REPO_ROOT / ".agents" / "plugins" / "openquizforge",
        REPO_ROOT / "integrations" / "antigravity" / "plugins" / "openquizforge",
    ]:
        manifest_path = plugin_root / "plugin.json"
        assert manifest_path.exists()
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert manifest["name"] == "openquizforge"
        assert isinstance(manifest["author"], dict) and manifest["author"]["name"]
        assert set(manifest.keys()).issubset(VALID_ANTIGRAVITY_PLUGIN_KEYS)
        assert len(manifest.get("suggestedPrompts", [])) <= 3

        mcp_cfg_path = plugin_root / "mcp_config.json"
        assert mcp_cfg_path.exists()
        mcp_cfg = json.loads(mcp_cfg_path.read_text(encoding="utf-8"))
        assert "openquizforge-mcp" in mcp_cfg["mcpServers"]
        srv_entry = mcp_cfg["mcpServers"]["openquizforge-mcp"]
        assert "C:/Users/" not in srv_entry.get("command", "")
        srv_keys = set(srv_entry.keys())
        assert srv_keys.issubset(VALID_ANTIGRAVITY_MCP_SERVER_KEYS)
        assert "type" not in srv_keys
        assert "timeout" not in srv_keys

        rules_path = plugin_root / "rules" / "AGENTS.md"
        assert rules_path.exists()
        rules_text = rules_path.read_text(encoding="utf-8")
        assert not rules_text.lstrip().startswith("---"), "Antigravity plugin rules/AGENTS.md must not have frontmatter"

        _assert_valid_skill_md(plugin_root / "skills" / "openquiz-generator" / "SKILL.md")

    # 2. Claude Code root & portable plugin
    assert (REPO_ROOT / "CLAUDE.md").exists()
    root_mcp = json.loads((REPO_ROOT / ".mcp.json").read_text(encoding="utf-8"))
    assert "openquizforge" in root_mcp["mcpServers"]
    _assert_valid_skill_md(REPO_ROOT / ".claude" / "skills" / "openquiz-generator" / "SKILL.md")

    claude_plugin = json.loads(
        (REPO_ROOT / "integrations" / "claude" / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
    )
    assert claude_plugin["name"] == "openquizforge"
    claude_mcp = json.loads(
        (REPO_ROOT / "integrations" / "claude" / ".mcp.json").read_text(encoding="utf-8")
    )
    assert "openquizforge" in claude_mcp["mcpServers"]
    _assert_valid_skill_md(
        REPO_ROOT / "integrations" / "claude" / "skills" / "openquiz-generator" / "SKILL.md"
    )

    # 3. OpenAI Codex root & portable skill + config.toml.snippet
    assert (REPO_ROOT / "AGENTS.md").exists()
    _assert_valid_skill_md(REPO_ROOT / ".agents" / "skills" / "openquiz-generator" / "SKILL.md")
    _assert_valid_skill_md(
        REPO_ROOT / "integrations" / "codex" / "skills" / "openquiz-generator" / "SKILL.md"
    )
    codex_toml = (REPO_ROOT / "integrations" / "codex" / "config.toml.snippet").read_text(encoding="utf-8")
    assert "[mcp_servers.openquizforge]" in codex_toml
