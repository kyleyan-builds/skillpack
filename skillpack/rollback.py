"""Rollback a skill to a previous version from backup."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

from rich.console import Console

from skillpack.config import SKILLS_DIR, BACKUPS_DIR, SKILL_MANIFEST, SKILL_CONTENT, ensure_dirs
from skillpack.db import record, get_skill_record
from skillpack.lockfile import lock_skill


def run_rollback(console: Console, *, skill_version: str) -> None:
    """Rollback skill@version from backup."""
    ensure_dirs()

    if "@" not in skill_version:
        console.print("[red]Format: skill-name@version (e.g. my-skill@1.0.0)[/red]")
        raise SystemExit(1)

    skill_name, version = skill_version.split("@", 1)
    backup_dir = BACKUPS_DIR / skill_name / version

    if not backup_dir.exists():
        # List available backups
        skill_backups = BACKUPS_DIR / skill_name
        if skill_backups.exists():
            versions = sorted(d.name for d in skill_backups.iterdir() if d.is_dir())
            console.print(
                f"[red]No backup for v{version}.[/red]\n"
                f"Available: {', '.join(versions)}"
            )
        else:
            console.print(f"[red]No backups found for '{skill_name}'.[/red]")
        raise SystemExit(1)

    dest = SKILLS_DIR / skill_name

    # Backup current before rollback
    if dest.exists():
        current_toml = dest / SKILL_MANIFEST
        if current_toml.exists():
            data = tomllib.loads(current_toml.read_text())
            cur_ver = data.get("skill", {}).get("version", "current")
            cur_backup = BACKUPS_DIR / skill_name / cur_ver
            if not cur_backup.exists():
                cur_backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(dest, cur_backup)
        shutil.rmtree(dest)

    shutil.copytree(backup_dir, dest)

    # Re-inject into CLAUDE.md
    rec = get_skill_record(skill_name)
    scope = rec.get("scope", "project") if rec else "project"

    record(skill_name, version, "rollback", "rollback", str(dest), scope=scope)
    lock_skill(skill_name, version, "rollback")

    from skillpack.installer import _inject_to_claude
    _inject_to_claude(console, skill_name, version, dest, scope)

    console.print(
        f"[green]Rolled back [bold]{skill_name}[/bold] to v{version}[/green]"
    )
