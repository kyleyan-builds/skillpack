"""List active skills by scanning CLAUDE.md files."""

from __future__ import annotations

from pathlib import Path

from rich.console import Console
from rich.table import Table

from skillpack.claude_md import find_managed_blocks, read_claude_md
from skillpack.config import CLAUDE_GLOBAL_MD, get_project_claude_md, get_command_dir


def run_list(console: Console) -> None:
    """Display all active skills organized by scope."""

    # 1. Global skills
    global_text = read_claude_md(CLAUDE_GLOBAL_MD)
    global_blocks = find_managed_blocks(global_text)

    # 2. Project skills
    project_md = get_project_claude_md()
    project_text = read_claude_md(project_md)
    project_blocks = find_managed_blocks(project_text)

    # 3. Slash commands
    cmd_dir = get_command_dir()
    command_skills: list[str] = []
    if cmd_dir.exists():
        for f in sorted(cmd_dir.iterdir()):
            if f.suffix == ".md":
                command_skills.append(f.stem)

    if not global_blocks and not project_blocks and not command_skills:
        console.print(
            "[dim]No skills installed. Run `skillpack install` to get started.[/dim]"
        )
        return

    if global_blocks:
        console.print(
            "\n[bold]GLOBAL[/bold]  [dim](~/.claude/CLAUDE.md)[/dim]"
        )
        table = Table(show_header=False, box=None, padding=(0, 2))
        for block in global_blocks:
            table.add_row(
                f"  {block.name}", f"v{block.version}", "[green]active[/green]"
            )
        console.print(table)

    if project_blocks:
        console.print(
            "\n[bold]PROJECT[/bold]  [dim](./CLAUDE.md)[/dim]"
        )
        table = Table(show_header=False, box=None, padding=(0, 2))
        for block in project_blocks:
            table.add_row(
                f"  {block.name}", f"v{block.version}", "[green]active[/green]"
            )
        console.print(table)

    if command_skills:
        console.print(
            "\n[bold]COMMANDS[/bold]  [dim](.claude/commands/)[/dim]"
        )
        table = Table(show_header=False, box=None, padding=(0, 2))
        for name in command_skills:
            table.add_row(
                f"  /{name}", "", "[blue]slash command[/blue]"
            )
        console.print(table)

    console.print()
