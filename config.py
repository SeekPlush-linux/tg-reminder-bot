"""Application configuration loaded from environment variables (.env)."""

from __future__ import annotations

import os
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "").strip()

TIMEZONE_NAME: str = os.getenv("TIMEZONE", "UTC").strip() or "UTC"
try:
    TIMEZONE = ZoneInfo(TIMEZONE_NAME)
except Exception as exc:  # pragma: no cover - configuration error
    raise SystemExit(f"Invalid TIMEZONE {TIMEZONE_NAME!r}: {exc}") from exc

DB_PATH: str = os.getenv("DB_PATH", "reminders.db").strip() or "reminders.db"

try:
    CHECK_INTERVAL: int = max(1, int(os.getenv("CHECK_INTERVAL", "10")))
except ValueError as exc:  # pragma: no cover - configuration error
    raise SystemExit("CHECK_INTERVAL must be a whole number of seconds.") from exc
