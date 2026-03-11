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
            scope       TEXT DEFAULT 'project',
            timestamp   TEXT NOT NULL
        )
        """
    )
    # Migration: add scope column for existing v0.1 databases
    try:
        conn.execute("SELECT scope FROM history LIMIT 1")
    except sqlite3.OperationalError:
        conn.execute("ALTER TABLE history ADD COLUMN scope TEXT DEFAULT 'project'")
    conn.commit()
    return conn


def record(
    skill_name: str,
    version: str,
    source: str,
    action: str,
    target_path: str | None = None,
    scope: str = "project",
) -> None:
    """Record an action (install, uninstall, sync, rollback)."""
    conn = _connect()
    conn.execute(
        "INSERT INTO history (skill_name, version, source, action, target_path, scope, timestamp) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            skill_name,
            version,
            source,
            action,
            str(target_path) if target_path else None,
            scope,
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


def get_installed_skills_by_scope(scope: str) -> list[dict[str, Any]]:
    """Return installed skills filtered by scope (global/project/command)."""
    conn = _connect()
    rows = conn.execute(
        """
        SELECT h.*
        FROM history h
        INNER JOIN (
            SELECT skill_name, scope, MAX(id) AS max_id
            FROM history
            GROUP BY skill_name, scope
        ) latest ON h.id = latest.max_id
        WHERE h.action != 'uninstall' AND h.scope = ?
        ORDER BY h.skill_name
        """,
        (scope,),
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
