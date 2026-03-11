"""GitHub API interaction with optional auth."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx

from skillpack.auth import get_token
from skillpack.config import GITHUB_API


def _headers() -> dict[str, str]:
    headers = {"Accept": "application/vnd.github+json"}
    token = get_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _get(path: str) -> httpx.Response:
    url = f"{GITHUB_API}{path}"
    resp = httpx.get(url, headers=_headers(), timeout=15, follow_redirects=True)
    if resp.status_code == 403 and "rate limit" in resp.text.lower():
        raise RuntimeError(
            "GitHub API rate limit exceeded. "
            "Run `skillpack auth` to set a token (5000 req/hr)."
        )
    return resp


def list_repo_contents(owner: str, repo: str, path: str = "") -> list[dict[str, Any]]:
    """List files/dirs at a path in a repo (default branch)."""
    resp = _get(f"/repos/{owner}/{repo}/contents/{path}")
    resp.raise_for_status()
    return resp.json()


def get_file_content(owner: str, repo: str, path: str) -> bytes:
    """Download raw file content from a repo."""
    url = f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/{path}"
    resp = httpx.get(url, headers=_headers(), timeout=15, follow_redirects=True)
    resp.raise_for_status()
    return resp.content


def list_tags(owner: str, repo: str) -> list[dict[str, Any]]:
    """List git tags (used as versions)."""
    resp = _get(f"/repos/{owner}/{repo}/tags")
    resp.raise_for_status()
    return resp.json()


def get_latest_release(owner: str, repo: str) -> dict[str, Any] | None:
    """Get the latest release, or None."""
    resp = _get(f"/repos/{owner}/{repo}/releases/latest")
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    return resp.json()


def download_skill_from_repo(
    owner: str, repo: str, skill_name: str, dest: Path
) -> dict[str, Any]:
    """Download a skill directory from a GitHub repo into *dest*.

    Looks for the skill at the repo root or under a ``skills/`` prefix.
    Returns the parsed skill.toml as a dict.
    """
    import sys

    if sys.version_info >= (3, 11):
        import tomllib
    else:
        import tomli as tomllib

    # Try common skill directory layouts
    first_status = None
    for prefix in (skill_name, f"skills/{skill_name}", f"examples/{skill_name}"):
        resp = _get(f"/repos/{owner}/{repo}/contents/{prefix}")
        if first_status is None:
            first_status = resp.status_code
        if resp.status_code == 200:
            break
    else:
        # Distinguish "not found" from "no access"
        if first_status == 404 and not get_token():
            raise PermissionError(
                f"Could not access {owner}/{repo}. "
                f"If this is a private repo, run `skillpack auth` first."
            )
        raise FileNotFoundError(
            f"Skill '{skill_name}' not found in {owner}/{repo}. "
            f"Looked in: {skill_name}/, skills/{skill_name}/, examples/{skill_name}/"
        )

    dest.mkdir(parents=True, exist_ok=True)
    entries = resp.json()
    if isinstance(entries, dict):
        entries = [entries]

    for entry in entries:
        if entry["type"] == "file":
            content = get_file_content(owner, repo, entry["path"])
            (dest / entry["name"]).write_bytes(content)

    toml_path = dest / "skill.toml"
    if not toml_path.exists():
        raise FileNotFoundError(f"skill.toml missing in {owner}/{repo}/{prefix}")

    return tomllib.loads(toml_path.read_text())
