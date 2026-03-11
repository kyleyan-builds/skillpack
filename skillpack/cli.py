"""Typer CLI — 8 core commands."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

app = typer.Typer(
    name="skillpack",
    help="Manage Claude skills per project — install, sync, and version-control.",
    add_completion=False,
    no_args_is_help=True,
)
console = Console()


# ── init ──────────────────────────────────────────────────────────────
@app.command()
def init() -> None:
    """Interactive setup — generates .skillsync.yaml and scans global CLAUDE.md."""
    from skillpack.init import run_init

    run_init(console)


# ── auth ──────────────────────────────────────────────────────────────
@app.command()
def auth(
    remove: bool = typer.Option(False, "--remove", help="Remove stored token."),
) -> None:
    """Store a GitHub token and set default skill source."""
    from skillpack.auth import run_auth

    run_auth(console, remove=remove)


# ── install ───────────────────────────────────────────────────────────
@app.command()
def install(
    source: Optional[str] = typer.Argument(
        None,
        help="GitHub source (user/repo) or skill name (uses default source).",
    ),
    skill: Optional[str] = typer.Option(
        None, "--skill", "-s", help="Specific skill name to install."
    ),
    local: Optional[Path] = typer.Option(
        None, "--local", "-l", help="Install from a local path."
    ),
    is_global: bool = typer.Option(
        False, "--global", help="Install globally to ~/.claude/CLAUDE.md."
    ),
    command: Optional[str] = typer.Option(
        None,
        "--command",
        "-c",
        help="Install as slash command to .claude/commands/.",
    ),
) -> None:
    """Install a skill — writes directly to CLAUDE.md so Claude picks it up."""
    from skillpack.installer import run_install

    run_install(
        console,
        source=source,
        skill=skill,
        local=local,
        is_global=is_global,
        command=command,
    )


# ── uninstall ─────────────────────────────────────────────────────────
@app.command()
def uninstall(
    skill_name: str = typer.Argument(..., help="Skill name to uninstall."),
    purge: bool = typer.Option(
        False, "--purge", help="Also remove backups and history."
    ),
    is_global: bool = typer.Option(
        False, "--global", help="Remove only from global ~/.claude/CLAUDE.md."
    ),
    command: Optional[str] = typer.Option(
        None, "--command", "-c", help="Remove only from .claude/commands/."
    ),
) -> None:
    """Remove an installed skill from CLAUDE.md."""
    from skillpack.installer import run_uninstall

    run_uninstall(
        console,
        skill_name=skill_name,
        purge=purge,
        is_global=is_global,
        command=command,
    )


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
    """Sync all skills defined in .skillsync.yaml into CLAUDE.md."""
    from skillpack.sync import run_sync

    run_sync(console, dry_run=dry_run, allow_downgrade=allow_downgrade)


# ── list ──────────────────────────────────────────────────────────────
@app.command(name="list")
def list_skills() -> None:
    """List all active skills — global, project, and commands."""
    from skillpack.listing import run_list

    run_list(console)


# ── show ─────────────────────────────────────────────────────────────
@app.command()
def show(
    name: str = typer.Argument(..., help="Skill name to display."),
) -> None:
    """Show what a skill does — display its content and metadata."""
    from skillpack.listing import run_show

    run_show(console, name)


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
