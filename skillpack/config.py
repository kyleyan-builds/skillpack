"""Shared paths and constants."""

from __future__ import annotations

from pathlib import Path

# ── Global paths ──────────────────────────────────────────────────────
SKILLPACK_HOME = Path.home() / ".skillpack"
SKILLS_DIR = SKILLPACK_HOME / "skills"
BACKUPS_DIR = SKILLPACK_HOME / "backups"
CONFIG_FILE = SKILLPACK_HOME / "config.toml"
DB_FILE = SKILLPACK_HOME / "db.sqlite"

# ── Project-level files ──────────────────────────────────────────────
SKILLSYNC_FILE = ".skillsync.yaml"
LOCK_FILE = "skills.lock"

# ── Skill structure ──────────────────────────────────────────────────
SKILL_MANIFEST = "skill.toml"
SKILL_CONTENT = "SKILL.md"
SKILL_CHANGELOG = "CHANGELOG.md"

# ── GitHub ───────────────────────────────────────────────────────────
GITHUB_API = "https://api.github.com"


def ensure_dirs() -> None:
    """Create required directories if they don't exist."""
    SKILLPACK_HOME.mkdir(parents=True, exist_ok=True)
    SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
