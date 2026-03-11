"""GitHub token storage and retrieval."""

from __future__ import annotations

import sys

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

import tomli_w
from rich.console import Console

from skillpack.config import CONFIG_FILE, SKILLPACK_HOME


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
