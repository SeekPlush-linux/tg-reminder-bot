"""SQLite persistence for reminders.

Reminder times are stored as UTC ISO strings so they can be compared
lexicographically in SQL. A single process-wide connection is used; aiosqlite
serialises access to it from the polling handlers and the scheduler.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import aiosqlite

from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS reminders (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    chat_id    INTEGER NOT NULL,
    message    TEXT    NOT NULL,
    remind_at  TEXT    NOT NULL,
    created_at TEXT    NOT NULL,
    sent       INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_reminders_due
    ON reminders (sent, remind_at);

CREATE INDEX IF NOT EXISTS idx_reminders_user
    ON reminders (user_id, sent, remind_at);
"""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def to_iso(value: datetime) -> str:
    """Convert an aware datetime to a UTC string used in the database."""
    return (
        value.astimezone(timezone.utc)
        .replace(microsecond=0)
        .strftime("%Y-%m-%dT%H:%M:%S")
    )


def from_iso(value: str) -> datetime:
    """Parse a database timestamp back into an aware UTC datetime."""
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.executescript(SCHEMA)
        await db.commit()


async def add_reminder(
    user_id: int,
    chat_id: int,
    message: str,
    remind_at: datetime,
) -> int:
    async with aiosqlite.connect(DB_PATH, timeout=30) as db:
        cursor = await db.execute(
            """
            INSERT INTO reminders (user_id, chat_id, message, remind_at, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, chat_id, message, to_iso(remind_at), to_iso(utc_now())),
        )
        await db.commit()
        return int(cursor.lastrowid)


async def get_reminders_for_user(user_id: int) -> list[dict[str, Any]]:
    """Return all unsent reminders belonging to a user, soonest first."""
    async with aiosqlite.connect(DB_PATH, timeout=30) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT * FROM reminders
            WHERE user_id = ? AND sent = 0
            ORDER BY remind_at ASC, id ASC
            """,
            (user_id,),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_due_reminders(limit: int = 100) -> list[dict[str, Any]]:
    """Return reminders whose time has arrived and that have not been sent."""
    async with aiosqlite.connect(DB_PATH, timeout=30) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT * FROM reminders
            WHERE sent = 0 AND remind_at <= ?
            ORDER BY remind_at ASC, id ASC
            LIMIT ?
            """,
            (to_iso(utc_now()), limit),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def delete_reminder(reminder_id: int, user_id: int) -> bool:
    """Delete one of the user's reminders. Returns True if a row was deleted."""
    async with aiosqlite.connect(DB_PATH, timeout=30) as db:
        cursor = await db.execute(
            "DELETE FROM reminders WHERE id = ? AND user_id = ?",
            (reminder_id, user_id),
        )
        await db.commit()
        return cursor.rowcount > 0


async def mark_sent(reminder_id: int) -> None:
    async with aiosqlite.connect(DB_PATH, timeout=30) as db:
        await db.execute(
            "UPDATE reminders SET sent = 1 WHERE id = ?",
            (reminder_id,),
        )
        await db.commit()
