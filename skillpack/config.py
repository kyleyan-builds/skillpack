"""Shared paths and constants."""

from __future__ import annotations

from pathlib import Path

# ── Global paths ──────────────────────────────────────────────────────
SKILLPACK_HOME = Path.home() / ".skillpack"
SKILLS_DIR = SKILLPACK_HOME / "skills"
BACKUPS_DIR = SKILLPACK_HOME / "backups"
CONFIG_FILE = SKILLPACK_HOME / "config.toml"
DB_FILE = SKILLPACK_HOME / "db.sqlite"

# ── Claude Code paths ────────────────────────────────────────────────
CLAUDE_GLOBAL_MD = Path.home() / ".claude" / "CLAUDE.md"
GLOBAL_CLAUDE_BACKUPS = BACKUPS_DIR / "global"
CLAUDE_COMMANDS_DIR_NAME = ".claude/commands"

# ── Project-level files ──────────────────────────────────────────────
SKILLSYNC_FILE = ".skillsync.yaml"
LOCK_FILE = "skills.lock"

# ── Skill structure ──────────────────────────────────────────────────
SKILL_MANIFEST = "skill.toml"
SKILL_CONTENT = "SKILL.md"
SKILL_CHANGELOG = "CHANGELOG.md"

# ── GitHub ───────────────────────────────────────────────────────────
GITHUB_API = "https://api.github.com"
DEFAULT_SOURCE_REPO = "kyleyan-builds/skillpack"


def ensure_dirs() -> None:
    """Create required directories if they don't exist."""
    SKILLPACK_HOME.mkdir(parents=True, exist_ok=True)
    SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    GLOBAL_CLAUDE_BACKUPS.mkdir(parents=True, exist_ok=True)


def get_project_claude_md() -> Path:
    """Return path to ./CLAUDE.md in current directory."""
    return Path.cwd() / "CLAUDE.md"


def get_command_dir() -> Path:
    """Return path to .claude/commands/ in current directory."""
    return Path.cwd() / CLAUDE_COMMANDS_DIR_NAME


def is_git_project() -> bool:
    """Check if current directory is inside a git repository."""
    cwd = Path.cwd()
    for parent in [cwd, *cwd.parents]:
        if (parent / ".git").exists():
            return True
    return False
