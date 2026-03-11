"""Tests for skillpack.lockfile — skills.lock TOML read/write."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from skillpack import lockfile


@pytest.fixture(autouse=True)
def _use_tmp_dir(tmp_path, monkeypatch):
    """Run every test with cwd set to a temporary directory so that
    skills.lock is created in isolation and never touches the real filesystem.
    """
    monkeypatch.chdir(tmp_path)


# ── read_lock ────────────────────────────────────────────────────────


class TestReadLock:
    def test_returns_empty_dict_when_missing(self):
        """When skills.lock does not exist, read_lock returns {}."""
        assert lockfile.read_lock() == {}

    def test_reads_existing_lock(self, tmp_path):
        lock = tmp_path / "skills.lock"
        lock.write_text('[skills.foo]\nversion = "1.0.0"\nsource = "github:a/b"\n')
        data = lockfile.read_lock()
        assert data["skills"]["foo"]["version"] == "1.0.0"
        assert data["skills"]["foo"]["source"] == "github:a/b"


# ── write_lock ───────────────────────────────────────────────────────


class TestWriteLock:
    def test_creates_file(self, tmp_path):
        lockfile.write_lock({"skills": {"bar": {"version": "2.0.0"}}})
        lock = tmp_path / "skills.lock"
        assert lock.exists()
        content = lock.read_text()
        assert "2.0.0" in content

    def test_overwrites_existing(self, tmp_path):
        lockfile.write_lock({"skills": {"a": {"version": "1.0.0"}}})
        lockfile.write_lock({"skills": {"b": {"version": "2.0.0"}}})
        data = lockfile.read_lock()
        assert "b" in data["skills"]
        # "a" was completely overwritten
        assert "a" not in data["skills"]


# ── lock_skill ───────────────────────────────────────────────────────


class TestLockSkill:
    def test_lock_new_skill(self):
        lockfile.lock_skill("my-skill", "1.0.0", "github:user/repo")
        data = lockfile.read_lock()
        entry = data["skills"]["my-skill"]
        assert entry["version"] == "1.0.0"
        assert entry["source"] == "github:user/repo"
        assert "locked_at" in entry

    def test_lock_skill_with_commit(self):
        lockfile.lock_skill("my-skill", "1.0.0", "github:user/repo", commit="abc123")
        data = lockfile.read_lock()
        assert data["skills"]["my-skill"]["commit"] == "abc123"

    def test_lock_skill_without_commit_has_no_commit_key(self):
        lockfile.lock_skill("my-skill", "1.0.0", "github:user/repo")
        data = lockfile.read_lock()
        assert "commit" not in data["skills"]["my-skill"]

    def test_lock_updates_existing_skill(self):
        lockfile.lock_skill("my-skill", "1.0.0", "github:user/repo")
        lockfile.lock_skill("my-skill", "2.0.0", "github:user/repo")
        data = lockfile.read_lock()
        assert data["skills"]["my-skill"]["version"] == "2.0.0"

    def test_lock_multiple_skills(self):
        lockfile.lock_skill("skill-a", "1.0.0", "github:a/a")
        lockfile.lock_skill("skill-b", "2.0.0", "github:b/b")
        data = lockfile.read_lock()
        assert "skill-a" in data["skills"]
        assert "skill-b" in data["skills"]
        assert data["skills"]["skill-a"]["version"] == "1.0.0"
        assert data["skills"]["skill-b"]["version"] == "2.0.0"

    def test_locked_at_is_iso_timestamp(self):
        lockfile.lock_skill("ts-skill", "0.1.0", "local:/tmp/x")
        data = lockfile.read_lock()
        ts = data["skills"]["ts-skill"]["locked_at"]
        # Basic check: ISO format contains "T" separator and timezone info
        assert "T" in ts


# ── unlock_skill ─────────────────────────────────────────────────────


class TestUnlockSkill:
    def test_unlock_existing_skill(self):
        lockfile.lock_skill("my-skill", "1.0.0", "github:user/repo")
        lockfile.unlock_skill("my-skill")
        data = lockfile.read_lock()
        assert "my-skill" not in data.get("skills", {})

    def test_unlock_nonexistent_skill_does_nothing(self):
        """Unlocking a skill that was never locked is a no-op."""
        lockfile.unlock_skill("ghost-skill")
        # Should not raise; lock file may or may not exist
        data = lockfile.read_lock()
        assert "ghost-skill" not in data.get("skills", {})

    def test_unlock_preserves_other_skills(self):
        lockfile.lock_skill("keep", "1.0.0", "github:k/k")
        lockfile.lock_skill("remove", "1.0.0", "github:r/r")
        lockfile.unlock_skill("remove")
        data = lockfile.read_lock()
        assert "keep" in data["skills"]
        assert "remove" not in data["skills"]


# ── get_locked_version ───────────────────────────────────────────────


class TestGetLockedVersion:
    def test_returns_version_when_locked(self):
        lockfile.lock_skill("my-skill", "3.2.1", "github:x/y")
        assert lockfile.get_locked_version("my-skill") == "3.2.1"

    def test_returns_none_when_missing(self):
        assert lockfile.get_locked_version("nope") is None

    def test_returns_none_on_empty_lock(self):
        """No lock file at all => None."""
        assert lockfile.get_locked_version("anything") is None

    def test_returns_updated_version_after_relock(self):
        lockfile.lock_skill("my-skill", "1.0.0", "github:x/y")
        lockfile.lock_skill("my-skill", "1.1.0", "github:x/y")
        assert lockfile.get_locked_version("my-skill") == "1.1.0"


# ── roundtrip integration ────────────────────────────────────────────


class TestLockfileRoundtrip:
    def test_lock_unlock_lock(self):
        """Lock -> unlock -> re-lock cycle."""
        lockfile.lock_skill("cycle", "1.0.0", "src")
        lockfile.unlock_skill("cycle")
        assert lockfile.get_locked_version("cycle") is None
        lockfile.lock_skill("cycle", "2.0.0", "src")
        assert lockfile.get_locked_version("cycle") == "2.0.0"

    def test_empty_write_then_lock(self):
        """Writing an empty dict then locking works."""
        lockfile.write_lock({})
        lockfile.lock_skill("fresh", "0.1.0", "local:/x")
        assert lockfile.get_locked_version("fresh") == "0.1.0"
