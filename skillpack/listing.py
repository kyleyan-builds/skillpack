"""List active skills by scanning CLAUDE.md files."""

from __future__ import annotations

import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from skillpack.claude_md import (
    find_managed_blocks,
    read_claude_md,
    detect_modification,
)
from skillpack.config import (
    CLAUDE_GLOBAL_MD,
    SKILLS_DIR,
    SKILL_MANIFEST,
    SKILL_CONTENT,
    get_project_claude_md,
    get_command_dir,
)


def _get_skill_description(skill_name: str) -> str:
    """Read description from installed skill's skill.toml."""
    toml_path = SKILLS_DIR / skill_name / SKILL_MANIFEST
    if not toml_path.exists():
        return ""
    try:
        data = tomllib.loads(toml_path.read_text())
        return data.get("skill", {}).get("description", "")
    except Exception:
        return ""


def _skill_status(path: Path, skill_name: str) -> str:
    """Return status string: description or 'modified' warning."""
    if detect_modification(path, skill_name):
        return "[yellow]modified[/yellow]"
    desc = _get_skill_description(skill_name)
    return f"[dim]{desc}[/dim]" if desc else ""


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
            status = _skill_status(CLAUDE_GLOBAL_MD, block.name)
            table.add_row(
                f"  {block.name}", f"v{block.version}", status
            )
        console.print(table)

    if project_blocks:
        console.print(
            "\n[bold]PROJECT[/bold]  [dim](./CLAUDE.md)[/dim]"
        )
        table = Table(show_header=False, box=None, padding=(0, 2))
        for block in project_blocks:
            status = _skill_status(project_md, block.name)
            table.add_row(
                f"  {block.name}", f"v{block.version}", status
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


def run_show(console: Console, name: str) -> None:
    """Display a skill's metadata and full content."""
    skill_dir = SKILLS_DIR / name

    if not skill_dir.exists():
        console.print(
            f"[dim]Skill '{name}' is not installed.[/dim]\n"
            f"[dim]Install it first: skillpack install {name}[/dim]"
        )
        return

    # Read metadata
    toml_path = skill_dir / SKILL_MANIFEST
    if toml_path.exists():
        try:
            data = tomllib.loads(toml_path.read_text())
            meta = data.get("skill", {})
        except Exception:
            meta = {}
    else:
        meta = {"name": name, "version": "unknown"}

    version = meta.get("version", "unknown")
    description = meta.get("description", "")
    author = meta.get("author", "")
    tags = meta.get("tags", [])

    # Header
    header = f"[bold]{meta.get('name', name)}[/bold]  v{version}"
    if author:
        header += f"  [dim]by {author}[/dim]"
    console.print(f"\n{header}")
    if description:
        console.print(f"[dim]{description}[/dim]")
    if tags:
        tag_str = "  ".join(f"[blue]#{t}[/blue]" for t in tags)
        console.print(tag_str)

    # Content
    content_path = skill_dir / SKILL_CONTENT
    if content_path.exists():
        content = content_path.read_text().strip()
        console.print()
        console.print(Panel(content, border_style="dim", expand=False))
    else:
        console.print("\n[dim]No SKILL.md content found.[/dim]")

    console.print()
