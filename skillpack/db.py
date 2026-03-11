"""SQLite history database."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from skillpack.config import DB_FILE, ensure_dirs


def _connect() -> sqlite3.Connection:
    ensure_dirs()
    conn = sqlite3.connect(str(DB_FILE))
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS history (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            skill_name  TEXT NOT NULL,
            version     TEXT NOT NULL,
            source      TEXT NOT NULL,
            action      TEXT NOT NULL,
            target_path TEXT,
            timestamp   TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def record(
    skill_name: str,
    version: str,
    source: str,
    action: str,
    target_path: str | None = None,
) -> None:
    """Record an action (install, uninstall, sync, reload, rollback)."""
    conn = _connect()
    conn.execute(
        "INSERT INTO history (skill_name, version, source, action, target_path, timestamp) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            skill_name,
            version,
            source,
            action,
            str(target_path) if target_path else None,
            datetime.now(timezone.utc).isoformat(),
        ),
    )
    conn.commit()
    conn.close()


def get_installed_skills() -> list[dict[str, Any]]:
    """Return the latest record per skill that isn't uninstalled."""
    conn = _connect()
    rows = conn.execute(
        """
        SELECT h.*
        FROM history h
        INNER JOIN (
            SELECT skill_name, MAX(id) AS max_id
            FROM history
            GROUP BY skill_name
        ) latest ON h.id = latest.max_id
        WHERE h.action != 'uninstall'
        ORDER BY h.skill_name
        """
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_skill_history(skill_name: str) -> list[dict[str, Any]]:
    """Return full history for a skill."""
    conn = _connect()
    rows = conn.execute(
        "SELECT * FROM history WHERE skill_name = ? ORDER BY id DESC",
        (skill_name,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_skill_record(skill_name: str) -> dict[str, Any] | None:
    """Return the latest record for a skill, or None."""
    conn = _connect()
    row = conn.execute(
        "SELECT * FROM history WHERE skill_name = ? ORDER BY id DESC LIMIT 1",
        (skill_name,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None
