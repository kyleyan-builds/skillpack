"""CLAUDE.md marker-based injection and management."""

from __future__ import annotations

import hashlib
import re
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


# ── Marker patterns ──────────────────────────────────────────────────
_START_RE = re.compile(
    r"^<!-- skillpack:start (?P<name>[\w.-]+)@(?P<version>\S+) -->$",
    re.MULTILINE,
)
_HASH_RE = re.compile(
    r"^<!-- skillpack:hash (?P<hash>\S+) -->$",
    re.MULTILINE,
)
_BLOCK_RE = re.compile(
    r"<!-- skillpack:start (?P<name>[\w.-]+)@(?P<version>\S+) -->\n"
    r"(?P<inner>.*?)"
    r"<!-- skillpack:end (?P=name) -->\n?",
    re.DOTALL,
)


@dataclass
class ManagedBlock:
    """A skillpack-managed section in a CLAUDE.md file."""

    name: str
    version: str
    content: str
    stored_hash: str | None


def _content_hash(content: str) -> str:
    return hashlib.sha256(content.encode()).hexdigest()[:16]


def _make_block(name: str, version: str, content: str) -> str:
    # Normalize: strip trailing newlines before hashing, so the hash
    # matches what find_managed_blocks() returns after parsing.
    normalized = content.strip("\n")
    h = _content_hash(normalized)
    return (
        f"<!-- skillpack:start {name}@{version} -->\n"
        f"<!-- skillpack:hash {h} -->\n"
        f"{content}\n"
        f"<!-- skillpack:end {name} -->\n"
    )


# ── Public API ───────────────────────────────────────────────────────

def read_claude_md(path: Path) -> str:
    """Read a CLAUDE.md file. Returns empty string if missing."""
    if path.exists():
        return path.read_text()
    return ""


def find_managed_blocks(text: str) -> list[ManagedBlock]:
    """Find all skillpack-managed blocks in text."""
    blocks = []
    for m in _BLOCK_RE.finditer(text):
        inner = m.group("inner")
        # Extract stored hash
        hash_match = _HASH_RE.search(inner)
        stored_hash = hash_match.group("hash") if hash_match else None
        # Remove hash line from content
        if hash_match:
            content = inner[: hash_match.start()] + inner[hash_match.end() :]
            content = content.strip("\n")
        else:
            content = inner.strip("\n")
        blocks.append(
            ManagedBlock(
                name=m.group("name"),
                version=m.group("version"),
                content=content,
                stored_hash=stored_hash,
            )
        )
    return blocks


def inject_skill(path: Path, name: str, version: str, content: str) -> None:
    """Inject or replace a skill block in a CLAUDE.md file.

    Creates the file and parent directories if they don't exist.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    text = read_claude_md(path)
    block = _make_block(name, version, content)

    if _BLOCK_RE.search(text.replace(r"\n", "\n")):
        # Check if this specific skill already exists
        pattern = re.compile(
            rf"<!-- skillpack:start {re.escape(name)}@\S+ -->\n"
            rf".*?"
            rf"<!-- skillpack:end {re.escape(name)} -->\n?",
            re.DOTALL,
        )
        if pattern.search(text):
            text = pattern.sub(block, text)
        else:
            # Other skills exist but not this one — append
            if text and not text.endswith("\n"):
                text += "\n"
            text += "\n" + block
    else:
        # No blocks at all — append
        if text and not text.endswith("\n"):
            text += "\n"
        if text:
            text += "\n"
        text += block

    path.write_text(text)


def remove_skill(path: Path, name: str) -> bool:
    """Remove a skill block from a CLAUDE.md file. Returns True if found."""
    text = read_claude_md(path)
    if not text:
        return False

    pattern = re.compile(
        rf"<!-- skillpack:start {re.escape(name)}@\S+ -->\n"
        rf".*?"
        rf"<!-- skillpack:end {re.escape(name)} -->\n?",
        re.DOTALL,
    )
    new_text, count = pattern.subn("", text)
    if count == 0:
        return False

    # Clean up extra blank lines
    new_text = re.sub(r"\n{3,}", "\n\n", new_text).rstrip("\n")
    if new_text:
        new_text += "\n"

    path.write_text(new_text)
    return True


def has_skill(path: Path, name: str) -> bool:
    """Check if a CLAUDE.md contains a managed block for this skill."""
    text = read_claude_md(path)
    pattern = re.compile(
        rf"<!-- skillpack:start {re.escape(name)}@", re.MULTILINE
    )
    return bool(pattern.search(text))


def detect_modification(path: Path, name: str) -> bool:
    """Check if user modified a managed skill block. Returns True if modified."""
    text = read_claude_md(path)
    blocks = find_managed_blocks(text)
    for block in blocks:
        if block.name == name:
            if block.stored_hash is None:
                return False  # No hash stored, can't tell
            current = _content_hash(block.content)
            return current != block.stored_hash
    return False  # Block not found


def backup_claude_md(path: Path, backup_dir: Path) -> Path | None:
    """Backup a CLAUDE.md file with timestamp. Returns backup path or None."""
    if not path.exists():
        return None
    backup_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    backup_path = backup_dir / f"CLAUDE.md.{ts}"
    shutil.copy2(path, backup_path)
    return backup_path
