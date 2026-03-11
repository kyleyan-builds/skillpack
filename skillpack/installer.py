"""Install and uninstall skills from GitHub or local paths."""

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
from skillpack.config import SKILLS_DIR, BACKUPS_DIR, SKILL_MANIFEST, ensure_dirs
from skillpack.db import record, get_skill_record
from skillpack.lockfile import lock_skill, unlock_skill
from skillpack.version import SemVer


def _read_skill_toml(path: Path) -> dict:
    toml_path = path / SKILL_MANIFEST
    if not toml_path.exists():
        raise FileNotFoundError(f"skill.toml not found in {path}")
    return tomllib.loads(toml_path.read_text())


def _backup_skill(skill_name: str, dest: Path) -> None:
    """Backup current skill version before overwriting."""
    if not dest.exists():
        return
    toml_data = _read_skill_toml(dest)
    version = toml_data.get("skill", {}).get("version", "unknown")
    backup_dir = BACKUPS_DIR / skill_name / version
    if backup_dir.exists():
        shutil.rmtree(backup_dir)
    backup_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(dest, backup_dir)


def run_install(
    console: Console,
    *,
    source: str | None,
    skill: str | None,
    local: Path | None,
) -> None:
    """Install a skill from GitHub or local path."""
    ensure_dirs()

    if local:
        _install_local(console, local)
    elif source:
        _install_github(console, source, skill)
    else:
        console.print(
            "[red]Provide a GitHub source (user/repo) or --local path.[/red]"
        )
        raise SystemExit(1)


def _install_local(console: Console, local_path: Path) -> None:
    """Install from a local directory."""
    local_path = local_path.expanduser().resolve()
    if not local_path.is_dir():
        console.print(f"[red]Not a directory: {local_path}[/red]")
        raise SystemExit(1)

    toml_data = _read_skill_toml(local_path)
    meta = toml_data.get("skill", {})
    name = meta.get("name", local_path.name)
    version = meta.get("version", "0.0.0")

    dest = SKILLS_DIR / name
    _backup_skill(name, dest)

    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(local_path, dest)

    record(name, version, f"local:{local_path}", "install", str(dest))
    lock_skill(name, version, f"local:{local_path}")

    console.print(
        f"[green]Installed [bold]{name}[/bold] v{version} from {local_path}[/green]"
    )


def _install_github(
    console: Console, source: str, skill_name: str | None
) -> None:
    """Install from a GitHub repo."""
    from skillpack.registry import download_skill_from_repo

    parts = source.split("/")
    if len(parts) != 2:
        console.print("[red]Source must be in format: user/repo[/red]")
        raise SystemExit(1)

    owner, repo = parts

    if not skill_name:
        # If no skill specified, use repo name as skill name
        skill_name = repo

    dest = SKILLS_DIR / skill_name
    _backup_skill(skill_name, dest)

    if dest.exists():
        shutil.rmtree(dest)

    console.print(f"[dim]Downloading {skill_name} from {source}...[/dim]")
    try:
        toml_data = download_skill_from_repo(owner, repo, skill_name, dest)
    except PermissionError as e:
        # Clean up empty dest dir if created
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

    record(skill_name, version, f"github:{source}", "install", str(dest))
    lock_skill(skill_name, version, f"github:{source}")

    console.print(
        f"[green]Installed [bold]{skill_name}[/bold] v{version} "
        f"from {source}[/green]"
    )


def run_uninstall(
    console: Console, *, skill_name: str, purge: bool = False
) -> None:
    """Remove an installed skill."""
    dest = SKILLS_DIR / skill_name
    if not dest.exists():
        console.print(f"[red]Skill '{skill_name}' is not installed.[/red]")
        raise SystemExit(1)

    rec = get_skill_record(skill_name)
    version = rec["version"] if rec else "unknown"

    # Backup before removal (unless purge)
    if not purge:
        _backup_skill(skill_name, dest)

    shutil.rmtree(dest)
    record(skill_name, version, "user", "uninstall", str(dest))
    unlock_skill(skill_name)

    if purge:
        backup_dir = BACKUPS_DIR / skill_name
        if backup_dir.exists():
            shutil.rmtree(backup_dir)

    console.print(
        f"[green]Uninstalled [bold]{skill_name}[/bold] v{version}"
        f"{'  (backups purged)' if purge else ''}[/green]"
    )
