"""Interactive init — generates .skillsync.yaml."""

from __future__ import annotations

from pathlib import Path

import yaml
from rich.console import Console

from skillpack.config import SKILLSYNC_FILE, SKILLS_DIR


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

    # Q1: GitHub username
    username = input("Your GitHub username: ").strip()
    if not username:
        console.print("[red]Username is required.[/red]")
        return

    # Q2: Default install path
    default_path = str(SKILLS_DIR)
    install_path = (
        input(f"Default skill install path [{default_path}]: ").strip()
        or default_path
    )

    # Q3: Project sync
    project_sync = (
        input("Also sync skills to this project? (./doc/skills/) [y/N] ")
        .strip()
        .lower()
    )

    # Build config
    targets = [install_path]
    if project_sync == "y":
        targets.append("./doc/skills/")

    config = {
        "sources": {
            "personal": f"{username}/my-skills",
        },
        "targets": targets,
        "skills": [],
    }

    output.write_text(yaml.dump(config, default_flow_style=False, sort_keys=False))

    console.print(f"\n[green]Created {SKILLSYNC_FILE}[/green]")
    console.print("[dim]Add skills to the list and run `skillpack sync`.[/dim]")
