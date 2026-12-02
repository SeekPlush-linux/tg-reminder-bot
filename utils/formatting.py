"""Formatting helpers for reminders."""

from __future__ import annotations

import html
from datetime import datetime, timezone

from config import TIMEZONE


def escape(text: str) -> str:
    """Escape user text for Telegram's HTML parse mode."""
    return html.escape(text, quote=False)


def format_local(value: datetime) -> str:
    """Format an aware datetime in the configured timezone."""
    return value.astimezone(TIMEZONE).strftime("%a, %d %b %Y at %H:%M")


def format_local_short(value: datetime) -> str:
    """Compact format used in inline keyboard buttons."""
    local = value.astimezone(TIMEZONE)
    now = datetime.now(TIMEZONE)
    if local.year != now.year:
        return local.strftime("%d.%m.%y %H:%M")
    return local.strftime("%d.%m %H:%M")


def humanize_delta(value: datetime, now: datetime | None = None) -> str:
    """Return a short relative description such as ``in 2 hours``."""
    reference = now or datetime.now(timezone.utc)
    seconds = int((value - reference).total_seconds())
    if seconds <= 0:
        return "now"

    units = (
        (604800, "week"),
        (86400, "day"),
        (3600, "hour"),
        (60, "minute"),
        (1, "second"),
    )
    for size, name in units:
        if seconds >= size:
            amount = seconds // size
            suffix = "" if amount == 1 else "s"
            return f"in {amount} {name}{suffix}"
    return "in a moment"


def truncate(text: str, limit: int) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"
