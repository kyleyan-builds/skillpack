"""skills.lock read/write — TOML format."""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

import tomli_w

from skillpack.config import LOCK_FILE


def _lock_path() -> Path:
    return Path.cwd() / LOCK_FILE


def read_lock() -> dict[str, Any]:
    """Read skills.lock from current directory. Returns empty dict if missing."""
    p = _lock_path()
    if not p.exists():
        return {}
    return tomllib.loads(p.read_text())


def write_lock(data: dict[str, Any]) -> None:
    """Write skills.lock to current directory."""
    _lock_path().write_text(tomli_w.dumps(data))


def lock_skill(
    skill_name: str,
    version: str,
    source: str,
    commit: str | None = None,
) -> None:
    """Add or update a skill entry in the lock file."""
    data = read_lock()
    data.setdefault("skills", {})
    data["skills"][skill_name] = {
        "version": version,
        "source": source,
        "locked_at": datetime.now(timezone.utc).isoformat(),
    }
    if commit:
        data["skills"][skill_name]["commit"] = commit
    write_lock(data)


def unlock_skill(skill_name: str) -> None:
    """Remove a skill from the lock file."""
    data = read_lock()
    skills = data.get("skills", {})
    if skill_name in skills:
        del skills[skill_name]
        write_lock(data)


def get_locked_version(skill_name: str) -> str | None:
    """Return the locked version for a skill, or None."""
    data = read_lock()
    entry = data.get("skills", {}).get(skill_name)
    return entry["version"] if entry else None
