"""Install and uninstall skills — writes directly to CLAUDE.md."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

from rich.console import Console

from skillpack import config
from skillpack.config import (
    SKILLS_DIR,
    BACKUPS_DIR,
    SKILL_MANIFEST,
    SKILL_CONTENT,
    CLAUDE_GLOBAL_MD,
    GLOBAL_CLAUDE_BACKUPS,
    ensure_dirs,
    get_project_claude_md,
    get_command_dir,
    is_git_project,
)
from skillpack.db import record, get_skill_record
from skillpack.lockfile import lock_skill, unlock_skill


def _read_skill_toml(path: Path) -> dict:
    toml_path = path / SKILL_MANIFEST
    if not toml_path.exists():
        raise FileNotFoundError(f"skill.toml not found in {path}")
    return tomllib.loads(toml_path.read_text())


def _backup_skill(skill_name: str, dest: Path) -> None:
    """Backup current skill version before overwriting."""
    if not dest.exists():
        return
    try:
        toml_data = _read_skill_toml(dest)
        version = toml_data.get("skill", {}).get("version", "unknown")
    except FileNotFoundError:
        version = "unknown"
    backup_dir = BACKUPS_DIR / skill_name / version
    if backup_dir.exists():
        shutil.rmtree(backup_dir)
    backup_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(dest, backup_dir)


def _resolve_scope(
    console: Console, is_global: bool, command: str | None
) -> str:
    """Determine install scope: project, global, or command."""
    if command:
        return "command"
    if is_global:
        return "global"
    if is_git_project():
        return "project"
    # Not in git — ask
    choice = input(
        "Not in a git project. Install globally (~/.claude/CLAUDE.md)? [Y/n] "
    ).strip().lower()
    if choice in ("", "y", "yes"):
        return "global"
    return "project"


def _inject_to_claude(
    console: Console,
    skill_name: str,
    version: str,
    skill_dir: Path,
    scope: str,
    command_name: str | None = None,
) -> None:
    """Read SKILL.md and inject into the appropriate CLAUDE.md."""
    from skillpack.claude_md import inject_skill, backup_claude_md

    content_path = skill_dir / SKILL_CONTENT
    if not content_path.exists():
        console.print(
            f"[yellow]No SKILL.md found. Skill stored but not injected into CLAUDE.md.[/yellow]"
        )
        return

    content = content_path.read_text()

    if scope == "command":
        cmd_dir = get_command_dir()
        cmd_dir.mkdir(parents=True, exist_ok=True)
        cmd_name = command_name or skill_name
        cmd_file = cmd_dir / f"{cmd_name}.md"
        cmd_file.write_text(content)
        console.print(f"  [dim]→ {cmd_file}[/dim]")

    elif scope == "global":
        backup_claude_md(CLAUDE_GLOBAL_MD, GLOBAL_CLAUDE_BACKUPS)
        CLAUDE_GLOBAL_MD.parent.mkdir(parents=True, exist_ok=True)
        inject_skill(CLAUDE_GLOBAL_MD, skill_name, version, content)
        console.print(f"  [dim]→ {CLAUDE_GLOBAL_MD}[/dim]")

    else:  # project
        target = get_project_claude_md()
        inject_skill(target, skill_name, version, content)
        console.print(f"  [dim]→ {target}[/dim]")


def _remove_from_claude(
    console: Console, skill_name: str, scope: str
) -> None:
    """Remove a skill's marker block from the appropriate CLAUDE.md."""
    from skillpack.claude_md import remove_skill, backup_claude_md

    if scope == "command":
        cmd_file = get_command_dir() / f"{skill_name}.md"
        if cmd_file.exists():
            cmd_file.unlink()
            console.print(f"  [dim]Removed {cmd_file}[/dim]")

    elif scope == "global":
        backup_claude_md(CLAUDE_GLOBAL_MD, GLOBAL_CLAUDE_BACKUPS)
        if remove_skill(CLAUDE_GLOBAL_MD, skill_name):
            console.print(f"  [dim]Removed from {CLAUDE_GLOBAL_MD}[/dim]")

    else:  # project
        target = get_project_claude_md()
        if remove_skill(target, skill_name):
            console.print(f"  [dim]Removed from {target}[/dim]")


# ── Main entry points ────────────────────────────────────────────────


def run_install(
    console: Console,
    *,
    source: str | None,
    skill: str | None,
    local: Path | None,
    is_global: bool = False,
    command: str | None = None,
) -> None:
    """Install a skill from GitHub or local path."""
    ensure_dirs()
    scope = _resolve_scope(console, is_global, command)

    if local:
        _install_local(console, local, scope=scope, command=command)
    elif source:
        # Support bare skill name with default source
        if "/" not in source:
            from skillpack.auth import get_default_source

            default = get_default_source()
            if default:
                _install_github(
                    console, default, source, scope=scope, command=command
                )
            else:
                console.print(
                    "[red]No default source. Use user/repo format "
                    "or run `skillpack auth` to set a default.[/red]"
                )
                raise SystemExit(1)
        else:
            _install_github(console, source, skill, scope=scope, command=command)
    else:
        console.print(
            "[red]No source specified.[/red]\n\n"
            "[dim]Examples:[/dim]\n"
            "  skillpack install code-reviewer              [dim]# from default source[/dim]\n"
            "  skillpack install myuser/repo --skill name   [dim]# from GitHub[/dim]\n"
            "  skillpack install --local ./my-skill         [dim]# from local dir[/dim]"
        )
        raise SystemExit(1)


def _install_local(
    console: Console,
    local_path: Path,
    *,
    scope: str = "project",
    command: str | None = None,
) -> None:
    """Install from a local directory."""
    local_path = local_path.expanduser().resolve()
    if not local_path.is_dir():
        console.print(f"[red]Not a directory: {local_path}[/red]")
        raise SystemExit(1)

    # Lenient: auto-generate metadata if no skill.toml
    try:
        toml_data = _read_skill_toml(local_path)
        meta = toml_data.get("skill", {})
        name = meta.get("name", local_path.name)
        version = meta.get("version", "0.1.0")
    except FileNotFoundError:
        console.print(
            "[yellow]No skill.toml found. Using directory name as skill name.[/yellow]"
        )
        name = local_path.name
        version = "0.1.0"

    dest = SKILLS_DIR / name
    _backup_skill(name, dest)

    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(local_path, dest)

    record(name, version, f"local:{local_path}", "install", str(dest), scope=scope)
    lock_skill(name, version, f"local:{local_path}")
    _inject_to_claude(console, name, version, dest, scope, command_name=command)

    console.print(
        f"[green]Installed [bold]{name}[/bold] v{version}[/green]"
    )


def _install_github(
    console: Console,
    source: str,
    skill_name: str | None,
    *,
    scope: str = "project",
    command: str | None = None,
) -> None:
    """Install from a GitHub repo."""
    from skillpack.registry import download_skill_from_repo

    parts = source.split("/")
    if len(parts) != 2:
        console.print("[red]Source must be in format: user/repo[/red]")
        raise SystemExit(1)

    owner, repo = parts

    if not skill_name:
        skill_name = repo

    dest = SKILLS_DIR / skill_name
    _backup_skill(skill_name, dest)

    if dest.exists():
        shutil.rmtree(dest)

    console.print(f"[dim]Downloading {skill_name} from {source}...[/dim]")
    try:
        toml_data = download_skill_from_repo(owner, repo, skill_name, dest)
    except PermissionError as e:
        if dest.exists() and not any(dest.iterdir()):
            dest.rmdir()
        console.print(f"[red]{e}[/red]")
        raise SystemExit(1)
    except FileNotFoundError as e:
        if dest.exists() and not any(dest.iterdir()):
            dest.rmdir()
        console.print(f"[red]{e}[/red]")
        raise SystemExit(1)
    except Exception as e:
        if dest.exists() and not any(dest.iterdir()):
            dest.rmdir()
        console.print(f"[red]Failed to download: {e}[/red]")
        raise SystemExit(1)

    meta = toml_data.get("skill", {})
    version = meta.get("version", "0.0.0")

    record(skill_name, version, f"github:{source}", "install", str(dest), scope=scope)
    lock_skill(skill_name, version, f"github:{source}")
    _inject_to_claude(console, skill_name, version, dest, scope, command_name=command)

    console.print(
        f"[green]Installed [bold]{skill_name}[/bold] v{version} "
        f"from {source}[/green]"
    )


def run_uninstall(
    console: Console,
    *,
    skill_name: str,
    purge: bool = False,
    is_global: bool = False,
    command: str | None = None,
) -> None:
    """Remove an installed skill.

    Without flags: remove from ALL scopes where found.
    With --global: remove only from global CLAUDE.md.
    With --command: remove only from .claude/commands/.
    """
    from skillpack.claude_md import find_managed_blocks, read_claude_md

    dest = SKILLS_DIR / skill_name
    if not dest.exists():
        console.print(f"[red]Skill '{skill_name}' is not installed.[/red]")
        raise SystemExit(1)

    rec = get_skill_record(skill_name)
    version = rec["version"] if rec else "unknown"

    # Targeted removal
    if is_global or command:
        scope = "global" if is_global else "command"
        _remove_from_claude(
            console, skill_name if not command else command, scope
        )
    else:
        # Remove from ALL scopes where found
        # 1. Project CLAUDE.md
        project_md = get_project_claude_md()
        project_blocks = find_managed_blocks(read_claude_md(project_md))
        if any(b.name == skill_name for b in project_blocks):
            _remove_from_claude(console, skill_name, "project")

        # 2. Global CLAUDE.md
        global_blocks = find_managed_blocks(read_claude_md(CLAUDE_GLOBAL_MD))
        if any(b.name == skill_name for b in global_blocks):
            _remove_from_claude(console, skill_name, "global")

        # 3. Commands
        cmd_dir = get_command_dir()
        if cmd_dir.exists():
            for md_file in cmd_dir.glob("*.md"):
                # Check if this file contains the skill content
                cmd_content = md_file.read_text()
                skill_content_path = dest / SKILL_CONTENT
                if skill_content_path.exists():
                    if cmd_content.strip() == skill_content_path.read_text().strip():
                        md_file.unlink()
                        console.print(f"  [dim]Removed {md_file}[/dim]")

    # Backup before removal (unless purge)
    if not purge:
        _backup_skill(skill_name, dest)

    shutil.rmtree(dest)
    scope = rec.get("scope", "project") if rec else "project"
    record(skill_name, version, "user", "uninstall", str(dest), scope=scope)
    unlock_skill(skill_name)

    if purge:
        backup_dir = BACKUPS_DIR / skill_name
        if backup_dir.exists():
            shutil.rmtree(backup_dir)

    console.print(
        f"[green]Uninstalled [bold]{skill_name}[/bold] v{version}"
        f"{'  (backups purged)' if purge else ''}[/green]"
    )
