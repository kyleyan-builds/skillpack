"""Typer CLI — 8 core commands."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

app = typer.Typer(
    name="skillpack",
    help="Simple AI Skill manager for Claude.",
    add_completion=False,
    no_args_is_help=True,
)
console = Console()


# ── init ──────────────────────────────────────────────────────────────
@app.command()
def init() -> None:
    """Interactive setup — generates .skillsync.yaml."""
    from skillpack.init import run_init

    run_init(console)


# ── auth ──────────────────────────────────────────────────────────────
@app.command()
def auth(
    remove: bool = typer.Option(False, "--remove", help="Remove stored token."),
) -> None:
    """Store a GitHub personal access token for API access."""
    from skillpack.auth import run_auth

    run_auth(console, remove=remove)


# ── install ───────────────────────────────────────────────────────────
@app.command()
def install(
    source: Optional[str] = typer.Argument(
        None, help="GitHub source, e.g. user/repo"
    ),
    skill: Optional[str] = typer.Option(
        None, "--skill", "-s", help="Specific skill name to install."
    ),
    local: Optional[Path] = typer.Option(
        None, "--local", "-l", help="Install from a local path."
    ),
) -> None:
    """Install a skill from GitHub or a local path."""
    from skillpack.installer import run_install

    run_install(console, source=source, skill=skill, local=local)


# ── uninstall ─────────────────────────────────────────────────────────
@app.command()
def uninstall(
    skill_name: str = typer.Argument(..., help="Skill name to uninstall."),
    purge: bool = typer.Option(
        False, "--purge", help="Also remove backups and history."
    ),
) -> None:
    """Remove an installed skill."""
    from skillpack.installer import run_uninstall

    run_uninstall(console, skill_name=skill_name, purge=purge)


# ── sync ──────────────────────────────────────────────────────────────
@app.command()
def sync(
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Show what would change without applying."
    ),
    allow_downgrade: bool = typer.Option(
        False, "--allow-downgrade", help="Allow downgrading to older versions."
    ),
) -> None:
    """Sync all skills defined in .skillsync.yaml."""
    from skillpack.sync import run_sync

    run_sync(console, dry_run=dry_run, allow_downgrade=allow_downgrade)


# ── list ──────────────────────────────────────────────────────────────
@app.command(name="list")
def list_skills() -> None:
    """List all installed skills and their status."""
    from skillpack.listing import run_list

    run_list(console)


# ── reload ────────────────────────────────────────────────────────────
@app.command()
def reload(
    skill_name: str = typer.Argument(..., help="Skill name to reload."),
) -> None:
    """Reload a local skill after modifications (auto-backs up first)."""
    from skillpack.reload import run_reload

    run_reload(console, skill_name=skill_name)


# ── rollback ──────────────────────────────────────────────────────────
@app.command()
def rollback(
    skill_version: str = typer.Argument(
        ..., help="Skill and version, e.g. my-skill@1.0.0"
    ),
) -> None:
    """Rollback a skill to a previous version from backup."""
    from skillpack.rollback import run_rollback

    run_rollback(console, skill_version=skill_version)
