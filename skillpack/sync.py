"""Parse .skillsync.yaml and sync skills into CLAUDE.md."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

import yaml
from rich.console import Console

from skillpack.config import (
    SKILLSYNC_FILE,
    SKILLS_DIR,
    SKILL_MANIFEST,
    BACKUPS_DIR,
    CLAUDE_GLOBAL_MD,
    ensure_dirs,
    get_project_claude_md,
)
from skillpack.db import record
from skillpack.lockfile import lock_skill
from skillpack.registry import download_skill_from_repo
from skillpack.version import SemVer, matches_range


def _load_skillsync() -> dict:
    p = Path.cwd() / SKILLSYNC_FILE
    if not p.exists():
        raise FileNotFoundError(
            f"{SKILLSYNC_FILE} not found. Run `skillpack init` first."
        )
    return yaml.safe_load(p.read_text())


def _get_installed_version(skill_dir: Path) -> str | None:
    toml_path = skill_dir / SKILL_MANIFEST
    if not toml_path.exists():
        return None
    data = tomllib.loads(toml_path.read_text())
    return data.get("skill", {}).get("version")


def run_sync(
    console: Console,
    *,
    dry_run: bool = False,
    allow_downgrade: bool = False,
) -> None:
    """Sync all skills in .skillsync.yaml into CLAUDE.md."""
    ensure_dirs()
    cfg = _load_skillsync()

    sources = cfg.get("sources", {})
    skills = cfg.get("skills", [])

    if not skills:
        console.print("[yellow]No skills defined in .skillsync.yaml[/yellow]")
        return

    # Resolve each source alias → owner/repo
    source_map: dict[str, tuple[str, str]] = {}
    for alias, repo_str in sources.items():
        parts = repo_str.split("/")
        if len(parts) == 2:
            source_map[alias] = (parts[0], parts[1])

    default_source = list(source_map.values())[0] if source_map else None

    for skill_entry in skills:
        if isinstance(skill_entry, str):
            skill_name = skill_entry
            version_range = "latest"
            scope = "project"
        elif isinstance(skill_entry, dict):
            skill_name = skill_entry["name"]
            version_range = skill_entry.get("version", "latest")
            scope = skill_entry.get("scope", "project")
        else:
            continue

        console.print(f"\n[bold]{skill_name}[/bold]")

        global_dir = SKILLS_DIR / skill_name
        current_version = _get_installed_version(global_dir)

        if default_source:
            owner, repo = default_source
            try:
                if dry_run:
                    console.print(f"  [dim]Would sync from {owner}/{repo}[/dim]")
                    continue

                import tempfile

                with tempfile.TemporaryDirectory() as tmp:
                    tmp_path = Path(tmp) / skill_name
                    toml_data = download_skill_from_repo(
                        owner, repo, skill_name, tmp_path
                    )
                    new_version = toml_data.get("skill", {}).get("version", "0.0.0")

                    # Version conflict check
                    if current_version:
                        try:
                            cur = SemVer.parse(current_version)
                            new = SemVer.parse(new_version)
                            if new < cur and not allow_downgrade:
                                console.print(
                                    f"  [yellow]Skipped: v{new_version} < v{current_version}. "
                                    f"Use --allow-downgrade to force.[/yellow]"
                                )
                                continue
                            if new == cur:
                                console.print(
                                    f"  [dim]Already at v{current_version}[/dim]"
                                )
                        except ValueError:
                            pass

                    # Backup and install
                    if global_dir.exists():
                        backup_dir = BACKUPS_DIR / skill_name / (current_version or "unknown")
                        if not backup_dir.exists():
                            backup_dir.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copytree(global_dir, backup_dir)
                        shutil.rmtree(global_dir)

                    shutil.copytree(tmp_path, global_dir)
                    record(
                        skill_name, new_version,
                        f"github:{owner}/{repo}", "sync",
                        str(global_dir), scope=scope,
                    )
                    lock_skill(skill_name, new_version, f"github:{owner}/{repo}")

                    # Inject into CLAUDE.md (warn if manually edited)
                    from skillpack.claude_md import detect_modification
                    from skillpack.installer import _inject_to_claude

                    target_md = (
                        CLAUDE_GLOBAL_MD if scope == "global"
                        else get_project_claude_md()
                    )
                    if detect_modification(target_md, skill_name):
                        console.print(
                            f"  [yellow]Note: {skill_name} was manually edited — overwriting[/yellow]"
                        )

                    _inject_to_claude(
                        console, skill_name, new_version, global_dir, scope
                    )

                    console.print(
                        f"  [green]Synced v{new_version}[/green]"
                    )

            except FileNotFoundError as e:
                console.print(f"  [red]{e}[/red]")
                continue
            except Exception as e:
                console.print(f"  [red]Error: {e}[/red]")
                continue
        else:
            if not global_dir.exists():
                console.print(f"  [red]Not installed and no source defined.[/red]")
                continue

            # Already installed, just re-inject
            from skillpack.installer import _inject_to_claude
            version = _get_installed_version(global_dir) or "unknown"
            _inject_to_claude(console, skill_name, version, global_dir, scope)
