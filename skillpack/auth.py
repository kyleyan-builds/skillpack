"""GitHub token storage and retrieval."""

from __future__ import annotations

import sys

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

import tomli_w
from rich.console import Console

from skillpack.config import CONFIG_FILE, SKILLPACK_HOME, DEFAULT_SOURCE_REPO


def _load_config() -> dict:
    if CONFIG_FILE.exists():
        return tomllib.loads(CONFIG_FILE.read_text())
    return {}


def _save_config(cfg: dict) -> None:
    SKILLPACK_HOME.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(tomli_w.dumps(cfg))


def get_token() -> str | None:
    """Return stored GitHub token, or None."""
    cfg = _load_config()
    return cfg.get("github", {}).get("token")


def get_default_source() -> str | None:
    """Return the default source repo, with fallback to built-in default."""
    cfg = _load_config()
    return cfg.get("defaults", {}).get("source") or DEFAULT_SOURCE_REPO


def run_auth(console: Console, *, remove: bool = False) -> None:
    """Interactive auth setup or removal."""
    if remove:
        cfg = _load_config()
        if "github" in cfg:
            del cfg["github"]
            _save_config(cfg)
            console.print("[green]Token removed.[/green]")
        else:
            console.print("No token stored.")
        return

    console.print(
        "[bold]GitHub Personal Access Token[/bold]\n"
        "Create one at: https://github.com/settings/tokens\n"
        "Scopes needed: [dim]repo (for private repos) or none (public only)[/dim]\n"
    )
    token = input("Paste your token: ").strip()
    if not token:
        console.print("[red]No token provided. Aborted.[/red]")
        return

    # Verify token
    import httpx

    resp = httpx.get(
        "https://api.github.com/user",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10,
    )
    if resp.status_code != 200:
        console.print(f"[red]Token verification failed (HTTP {resp.status_code}).[/red]")
        return

    user = resp.json().get("login", "unknown")
    rate = resp.headers.get("x-ratelimit-limit", "?")

    cfg = _load_config()
    cfg.setdefault("github", {})["token"] = token
    _save_config(cfg)

    console.print(
        f"[green]Authenticated as [bold]{user}[/bold] "
        f"(rate limit: {rate}/hr)[/green]"
    )

    # Default source
    console.print()
    default_source = input(
        "Default skill source repo? (e.g. myuser/my-skills, Enter to skip): "
    ).strip()
    if default_source:
        parts = default_source.split("/")
        if len(parts) == 2:
            cfg = _load_config()
            cfg.setdefault("defaults", {})["source"] = default_source
            _save_config(cfg)
            console.print(
                f"[green]Default source: [bold]{default_source}[/bold][/green]\n"
                f"[dim]Now you can run: skillpack install <skill-name>[/dim]"
            )
        else:
            console.print("[yellow]Skipped — format must be user/repo.[/yellow]")
