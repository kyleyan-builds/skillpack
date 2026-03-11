"""List installed skills and their status."""

from __future__ import annotations

import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

import yaml
from rich.console import Console
from rich.table import Table

from skillpack.config import SKILLS_DIR, SKILLSYNC_FILE, SKILL_MANIFEST
from skillpack.db import get_installed_skills


def _read_version(skill_dir: Path) -> str | None:
    toml_path = skill_dir / SKILL_MANIFEST
    if not toml_path.exists():
        return None
    data = tomllib.loads(toml_path.read_text())
    return data.get("skill", {}).get("version")


def run_list(console: Console) -> None:
    """Display all installed skills with status."""
    installed = get_installed_skills()

    # Determine which skills belong to a project config
    project_skills: set[str] = set()
    sync_path = Path.cwd() / SKILLSYNC_FILE
    if sync_path.exists():
        cfg = yaml.safe_load(sync_path.read_text()) or {}
        for entry in cfg.get("skills", []):
            if isinstance(entry, str):
                project_skills.add(entry)
            elif isinstance(entry, dict):
                project_skills.add(entry["name"])

    my_skills = []
    proj_skills = []

    for rec in installed:
        name = rec["skill_name"]
        skill_dir = SKILLS_DIR / name
        version = _read_version(skill_dir) or rec.get("version", "?")
        source = rec.get("source", "")
        is_local = source.startswith("local:")

        entry = {
            "name": name,
            "version": version,
            "is_local": is_local,
            "source": source,
        }

        if name in project_skills:
            proj_skills.append(entry)
        else:
            my_skills.append(entry)

    if not my_skills and not proj_skills:
        console.print("[dim]No skills installed. Run `skillpack install` to get started.[/dim]")
        return

    if my_skills:
        console.print("\n[bold]MY SKILLS[/bold]")
        table = Table(show_header=False, box=None, padding=(0, 2))
        for s in my_skills:
            status = "[dim]*local*[/dim]" if s["is_local"] else "[green]installed[/green]"
            table.add_row(f"  {s['name']}", f"v{s['version']}", status)
        console.print(table)

    if proj_skills:
        console.print("\n[bold]PROJECT SKILLS[/bold]")
        table = Table(show_header=False, box=None, padding=(0, 2))
        for s in proj_skills:
            status = "[dim]*local*[/dim]" if s["is_local"] else "[green]installed[/green]"
            table.add_row(f"  {s['name']}", f"v{s['version']}", status)
        console.print(table)

    console.print()
