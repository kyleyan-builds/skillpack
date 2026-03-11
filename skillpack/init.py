"""Interactive init — generates .skillsync.yaml and scans global CLAUDE.md."""

from __future__ import annotations

from pathlib import Path

import yaml
from rich.console import Console

from skillpack.config import SKILLSYNC_FILE, CLAUDE_GLOBAL_MD
from skillpack.claude_md import find_managed_blocks, read_claude_md


def run_init(console: Console) -> None:
    """Interactive setup to create .skillsync.yaml."""
    output = Path.cwd() / SKILLSYNC_FILE

    if output.exists():
        overwrite = input(
            f"{SKILLSYNC_FILE} already exists. Overwrite? [y/N] "
        ).strip().lower()
        if overwrite != "y":
            console.print("[dim]Aborted.[/dim]")
            return

    console.print("[bold]skillpack init[/bold]\n")

    # Q1: GitHub username / default source
    username = input("Your GitHub username: ").strip()
    if not username:
        console.print("[red]Username is required.[/red]")
        return

    default_repo = f"{username}/my-skills"
    source_repo = (
        input(f"Default skill source repo [{default_repo}]: ").strip()
        or default_repo
    )

    # Build config
    skill_config = {
        "sources": {
            "personal": source_repo,
        },
        "skills": [],
    }

    output.write_text(
        yaml.dump(skill_config, default_flow_style=False, sort_keys=False)
    )

    console.print(f"\n[green]Created {SKILLSYNC_FILE}[/green]")

    # Scan global CLAUDE.md for existing skills
    if CLAUDE_GLOBAL_MD.exists():
        global_text = read_claude_md(CLAUDE_GLOBAL_MD)
        blocks = find_managed_blocks(global_text)
        if blocks:
            console.print(
                f"\n[bold]Found {len(blocks)} skill(s) in "
                f"~/.claude/CLAUDE.md:[/bold]"
            )
            for i, b in enumerate(blocks, 1):
                console.print(f"  {i}. {b.name} (v{b.version})")

            console.print(
                "\n[dim]To move a skill from global to this project, run:[/dim]"
            )
            console.print(
                "[dim]  skillpack uninstall <name>  "
                "(removes from global)[/dim]"
            )
            console.print(
                "[dim]  skillpack install <name>    "
                "(re-installs to this project)[/dim]"
            )

    console.print(
        "\n[dim]Add skills to .skillsync.yaml and run `skillpack sync`.[/dim]"
    )
