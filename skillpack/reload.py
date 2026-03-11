"""Reload a local skill after modifications."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

from rich.console import Console

from skillpack.config import SKILLS_DIR, BACKUPS_DIR, SKILL_MANIFEST, ensure_dirs
from skillpack.db import record, get_skill_record


def run_reload(console: Console, *, skill_name: str) -> None:
    """Reload a skill: backup current, then re-read from source."""
    ensure_dirs()

    skill_dir = SKILLS_DIR / skill_name
    if not skill_dir.exists():
        console.print(f"[red]Skill '{skill_name}' is not installed.[/red]")
        raise SystemExit(1)

    # Read current version for backup
    toml_path = skill_dir / SKILL_MANIFEST
    if not toml_path.exists():
        console.print(f"[red]skill.toml not found in {skill_dir}[/red]")
        raise SystemExit(1)

    toml_data = tomllib.loads(toml_path.read_text())
    current_version = toml_data.get("skill", {}).get("version", "unknown")

    # Determine original source
    rec = get_skill_record(skill_name)
    if not rec:
        console.print(f"[red]No history found for '{skill_name}'.[/red]")
        raise SystemExit(1)

    source = rec["source"]

    # Backup current
    backup_dir = BACKUPS_DIR / skill_name / current_version
    if backup_dir.exists():
        shutil.rmtree(backup_dir)
    backup_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(skill_dir, backup_dir)
    console.print(f"[dim]Backed up v{current_version}[/dim]")

    # Reload from source
    if source.startswith("local:"):
        local_path = Path(source.removeprefix("local:")).expanduser().resolve()
        if not local_path.is_dir():
            console.print(f"[red]Source path no longer exists: {local_path}[/red]")
            raise SystemExit(1)

        shutil.rmtree(skill_dir)
        shutil.copytree(local_path, skill_dir)

        new_toml = tomllib.loads((skill_dir / SKILL_MANIFEST).read_text())
        new_version = new_toml.get("skill", {}).get("version", "unknown")

        record(skill_name, new_version, source, "reload", str(skill_dir))
        console.print(
            f"[green]Reloaded [bold]{skill_name}[/bold] "
            f"v{current_version} → v{new_version}[/green]"
        )

    elif source.startswith("github:"):
        from skillpack.registry import download_skill_from_repo

        repo_str = source.removeprefix("github:")
        parts = repo_str.split("/")
        if len(parts) != 2:
            console.print(f"[red]Invalid source: {source}[/red]")
            raise SystemExit(1)

        owner, repo = parts
        shutil.rmtree(skill_dir)

        toml_data = download_skill_from_repo(owner, repo, skill_name, skill_dir)
        new_version = toml_data.get("skill", {}).get("version", "unknown")

        record(skill_name, new_version, source, "reload", str(skill_dir))
        console.print(
            f"[green]Reloaded [bold]{skill_name}[/bold] "
            f"v{current_version} → v{new_version}[/green]"
        )
    else:
        console.print(f"[red]Unknown source type: {source}[/red]")
        raise SystemExit(1)
