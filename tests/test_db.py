"""Tests for skillpack.db — SQLite history database."""

from __future__ import annotations

from pathlib import Path

import pytest

import skillpack.config as config
from skillpack import db


@pytest.fixture(autouse=True)
def _isolate_db(tmp_path, monkeypatch):
    """Redirect DB_FILE and all global directories to a tmp_path so tests
    never touch the real ~/.skillpack filesystem.

    db.py does ``from skillpack.config import DB_FILE`` which creates a
    local binding inside the db module.  We must patch *both* locations
    so that _connect() picks up the temp path.
    """
    fake_home = tmp_path / ".skillpack"
    fake_home.mkdir()

    fake_db = fake_home / "db.sqlite"

    # Patch the canonical config module values (used by ensure_dirs)
    monkeypatch.setattr(config, "SKILLPACK_HOME", fake_home)
    monkeypatch.setattr(config, "SKILLS_DIR", fake_home / "skills")
    monkeypatch.setattr(config, "BACKUPS_DIR", fake_home / "backups")
    monkeypatch.setattr(config, "DB_FILE", fake_db)

    # Patch the local binding inside the db module (used by _connect)
    monkeypatch.setattr(db, "DB_FILE", fake_db)


# ── record ───────────────────────────────────────────────────────────


class TestRecord:
    def test_record_creates_entry(self):
        db.record("my-skill", "1.0.0", "github:a/b", "install", "/tmp/dest")
        rows = db.get_skill_history("my-skill")
        assert len(rows) == 1
        assert rows[0]["skill_name"] == "my-skill"
        assert rows[0]["version"] == "1.0.0"
        assert rows[0]["source"] == "github:a/b"
        assert rows[0]["action"] == "install"
        assert rows[0]["target_path"] == "/tmp/dest"

    def test_record_without_target_path(self):
        db.record("my-skill", "1.0.0", "user", "uninstall")
        rows = db.get_skill_history("my-skill")
        assert rows[0]["target_path"] is None

    def test_record_stores_timestamp(self):
        db.record("my-skill", "1.0.0", "github:a/b", "install")
        rows = db.get_skill_history("my-skill")
        ts = rows[0]["timestamp"]
        assert ts is not None
        # ISO format includes "T" separator
        assert "T" in ts

    def test_multiple_records(self):
        db.record("s", "1.0.0", "src", "install")
        db.record("s", "1.1.0", "src", "install")
        db.record("s", "1.1.0", "user", "uninstall")
        rows = db.get_skill_history("s")
        assert len(rows) == 3

    def test_record_with_scope(self):
        db.record("s", "1.0.0", "src", "install", scope="global")
        rows = db.get_skill_history("s")
        assert rows[0]["scope"] == "global"

    def test_record_default_scope_is_project(self):
        db.record("s", "1.0.0", "src", "install")
        rows = db.get_skill_history("s")
        assert rows[0]["scope"] == "project"

    def test_record_command_scope(self):
        db.record("s", "1.0.0", "src", "install", scope="command")
        rows = db.get_skill_history("s")
        assert rows[0]["scope"] == "command"


# ── get_skill_history ────────────────────────────────────────────────


class TestGetSkillHistory:
    def test_empty_history(self):
        assert db.get_skill_history("nonexistent") == []

    def test_returns_descending_order(self):
        db.record("s", "1.0.0", "src", "install")
        db.record("s", "2.0.0", "src", "install")
        rows = db.get_skill_history("s")
        # Most recent first (higher id first due to ORDER BY id DESC)
        assert rows[0]["version"] == "2.0.0"
        assert rows[1]["version"] == "1.0.0"

    def test_isolates_by_skill_name(self):
        db.record("alpha", "1.0.0", "src", "install")
        db.record("beta", "2.0.0", "src", "install")
        alpha_rows = db.get_skill_history("alpha")
        assert len(alpha_rows) == 1
        assert alpha_rows[0]["skill_name"] == "alpha"


# ── get_skill_record ─────────────────────────────────────────────────


class TestGetSkillRecord:
    def test_returns_none_for_unknown_skill(self):
        assert db.get_skill_record("ghost") is None

    def test_returns_latest_record(self):
        db.record("s", "1.0.0", "src", "install")
        db.record("s", "2.0.0", "src", "install")
        rec = db.get_skill_record("s")
        assert rec is not None
        assert rec["version"] == "2.0.0"

    def test_returns_dict(self):
        db.record("s", "1.0.0", "src", "install")
        rec = db.get_skill_record("s")
        assert isinstance(rec, dict)
        assert "id" in rec
        assert "skill_name" in rec
        assert "version" in rec
        assert "source" in rec
        assert "action" in rec
        assert "timestamp" in rec
        assert "scope" in rec

    def test_returns_scope(self):
        db.record("s", "1.0.0", "src", "install", scope="global")
        rec = db.get_skill_record("s")
        assert rec["scope"] == "global"


# ── get_installed_skills ─────────────────────────────────────────────


class TestGetInstalledSkills:
    def test_empty_when_no_history(self):
        assert db.get_installed_skills() == []

    def test_returns_installed_skill(self):
        db.record("s", "1.0.0", "src", "install")
        skills = db.get_installed_skills()
        assert len(skills) == 1
        assert skills[0]["skill_name"] == "s"

    def test_excludes_uninstalled_skill(self):
        db.record("s", "1.0.0", "src", "install")
        db.record("s", "1.0.0", "user", "uninstall")
        skills = db.get_installed_skills()
        assert len(skills) == 0

    def test_reinstalled_skill_is_included(self):
        db.record("s", "1.0.0", "src", "install")
        db.record("s", "1.0.0", "user", "uninstall")
        db.record("s", "2.0.0", "src", "install")
        skills = db.get_installed_skills()
        assert len(skills) == 1
        assert skills[0]["version"] == "2.0.0"

    def test_multiple_installed_skills(self):
        db.record("alpha", "1.0.0", "src", "install")
        db.record("beta", "1.0.0", "src", "install")
        db.record("gamma", "1.0.0", "src", "install")
        skills = db.get_installed_skills()
        names = [s["skill_name"] for s in skills]
        assert sorted(names) == ["alpha", "beta", "gamma"]

    def test_mixed_installed_and_uninstalled(self):
        db.record("keep", "1.0.0", "src", "install")
        db.record("remove", "1.0.0", "src", "install")
        db.record("remove", "1.0.0", "user", "uninstall")
        skills = db.get_installed_skills()
        names = [s["skill_name"] for s in skills]
        assert names == ["keep"]

    def test_ordered_by_skill_name(self):
        db.record("zebra", "1.0.0", "src", "install")
        db.record("apple", "1.0.0", "src", "install")
        skills = db.get_installed_skills()
        names = [s["skill_name"] for s in skills]
        assert names == ["apple", "zebra"]

    def test_sync_action_counts_as_installed(self):
        """Actions other than 'uninstall' keep the skill installed."""
        db.record("s", "1.0.0", "src", "sync")
        skills = db.get_installed_skills()
        assert len(skills) == 1

    def test_rollback_action_counts_as_installed(self):
        db.record("s", "2.0.0", "src", "install")
        db.record("s", "1.0.0", "src", "rollback")
        skills = db.get_installed_skills()
        assert len(skills) == 1
        assert skills[0]["version"] == "1.0.0"


# ── get_installed_skills_by_scope ────────────────────────────────────


class TestGetInstalledSkillsByScope:
    def test_filters_by_global_scope(self):
        db.record("global-skill", "1.0.0", "src", "install", scope="global")
        db.record("project-skill", "1.0.0", "src", "install", scope="project")
        skills = db.get_installed_skills_by_scope("global")
        assert len(skills) == 1
        assert skills[0]["skill_name"] == "global-skill"

    def test_filters_by_project_scope(self):
        db.record("global-skill", "1.0.0", "src", "install", scope="global")
        db.record("project-skill", "1.0.0", "src", "install", scope="project")
        skills = db.get_installed_skills_by_scope("project")
        assert len(skills) == 1
        assert skills[0]["skill_name"] == "project-skill"

    def test_filters_by_command_scope(self):
        db.record("cmd-skill", "1.0.0", "src", "install", scope="command")
        db.record("project-skill", "1.0.0", "src", "install", scope="project")
        skills = db.get_installed_skills_by_scope("command")
        assert len(skills) == 1
        assert skills[0]["skill_name"] == "cmd-skill"

    def test_empty_when_no_matching_scope(self):
        db.record("s", "1.0.0", "src", "install", scope="project")
        skills = db.get_installed_skills_by_scope("global")
        assert len(skills) == 0

    def test_excludes_uninstalled(self):
        db.record("s", "1.0.0", "src", "install", scope="global")
        db.record("s", "1.0.0", "user", "uninstall", scope="global")
        skills = db.get_installed_skills_by_scope("global")
        assert len(skills) == 0
