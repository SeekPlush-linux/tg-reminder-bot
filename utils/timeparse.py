"""Utilities for parsing user-supplied times and formatting datetimes."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from config import TIMEZONE


class TimeParseError(ValueError):
    """Raised when a user-provided time cannot be understood."""


_EXAMPLE_HELP = (
    "Try something like <code>10m</code>, <code>2h 30m</code>, <code>1d</code>, "
    "<code>2026-12-24 18:00</code>, <code>24.12.2026 18:00</code>, "
    "<code>18:00</code>, or <code>tomorrow 09:00</code>."
)

_UNITS: dict[str, int] = {
    "s": 1,
    "sec": 1,
    "secs": 1,
    "second": 1,
    "seconds": 1,
    "m": 60,
    "min": 60,
    "mins": 60,
    "minute": 60,
    "minutes": 60,
    "h": 3600,
    "hr": 3600,
    "hrs": 3600,
    "hour": 3600,
    "hours": 3600,
    "d": 86400,
    "day": 86400,
    "days": 86400,
    "w": 604800,
    "week": 604800,
    "weeks": 604800,
}

_DURATION_TOKEN = re.compile(
    r"(\d+)\s*(weeks?|w|days?|d|hours?|hrs?|h|minutes?|mins?|m|seconds?|secs?|s)",
    re.IGNORECASE,
)

_DATE_FORMATS: tuple[tuple[str, bool, bool], ...] = (
    # (format, has_date, has_time)
    ("%Y-%m-%d %H:%M:%S", True, True),
    ("%Y-%m-%d %H:%M", True, True),
    ("%Y-%m-%d", True, False),
    ("%d.%m.%Y %H:%M:%S", True, True),
    ("%d.%m.%Y %H:%M", True, True),
    ("%d.%m.%Y", True, False),
    ("%d.%m.%y %H:%M", True, True),
    ("%d.%m.%y", True, False),
    ("%d/%m/%Y %H:%M", True, True),
    ("%d/%m/%Y", True, False),
    ("%d.%m %H:%M", True, True),
    ("%d.%m", True, False),
    ("%d/%m %H:%M", True, True),
    ("%d/%m", True, False),
    ("%H:%M:%S", False, True),
    ("%H:%M", False, True),
)


def parse_when(raw: str, now: datetime | None = None) -> datetime:
    """Parse a duration or an absolute date/time into an aware UTC datetime.

    Durations are relative to ``now`` (defaults to the current time), e.g.
    ``10m``, ``2h 30m``, ``in 3 days``. Absolute values are interpreted in the
    configured timezone, e.g. ``18:00``, ``tomorrow 09:00``, ``24.12.2026``.
    """
    text = raw.strip()
    if not text:
        raise TimeParseError("Please send a time.\n\n" + _EXAMPLE_HELP)

    reference = now.astimezone(timezone.utc) if now else datetime.now(timezone.utc)

    # Durations first: "10m", "in 2 hours", "1d 30m", "3 days from now".
    duration = _parse_duration(text, reference)
    if duration is not None:
        return duration

    absolute = _parse_absolute(text, reference)
    if absolute is not None:
        if absolute <= reference:
            raise TimeParseError(
                "That time is in the past. Please choose a future time."
            )
        return absolute

    raise TimeParseError("I couldn't understand that time.\n\n" + _EXAMPLE_HELP)


def _parse_duration(text: str, now: datetime) -> datetime | None:
    cleaned = text.lower().strip()
    cleaned = re.sub(r"^(in|after)\s+", "", cleaned)
    cleaned = re.sub(r"\s+(from now|later)$", "", cleaned)
    if not cleaned:
        return None

    position = 0
    total_seconds = 0
    found = False

    for match in _DURATION_TOKEN.finditer(cleaned):
        if cleaned[position : match.start()].strip():
            return None
        amount = int(match.group(1))
        unit = _UNITS[match.group(2).lower()]
        total_seconds += amount * unit
        position = match.end()
        found = True

    if not found or cleaned[position:].strip():
        return None

    if total_seconds <= 0:
        raise TimeParseError("The duration must be greater than zero.")

    return now + timedelta(seconds=total_seconds)


def _parse_absolute(text: str, now: datetime) -> datetime | None:
    cleaned = " ".join(text.lower().split())
    cleaned = re.sub(r"^at\s+", "", cleaned)
    cleaned = re.sub(r"^on\s+", "", cleaned)

    # ISO 8601 with a "T" separator: 2026-12-24T18:00
    cleaned = re.sub(
        r"^(\d{4}-\d{2}-\d{2})t(\d{1,2}:\d{2}(?::\d{2})?)$", r"\1 \2", cleaned
    )

    # "today", "tomorrow", optionally followed by a time.
    special = re.fullmatch(
        r"(today|tomorrow)(?:\s+(?:at\s+)?(\d{1,2}):(\d{2}))?", cleaned
    )
    if special:
        day = now.astimezone(TIMEZONE).date()
        if special.group(1) == "tomorrow":
            day += timedelta(days=1)
        hour = int(special.group(2)) if special.group(2) else 9
        minute = int(special.group(3)) if special.group(3) else 0
        return _make_aware(day, hour, minute)

    for fmt, has_date, has_time in _DATE_FORMATS:
        try:
            parsed = datetime.strptime(cleaned, fmt)
        except ValueError:
            continue

        local_now = now.astimezone(TIMEZONE)

        if not has_date:
            # Time only: today, or tomorrow if that time already passed today.
            candidate = _make_aware(local_now.date(), parsed.hour, parsed.minute)
            if candidate <= now:
                candidate = _make_aware(
                    local_now.date() + timedelta(days=1),
                    parsed.hour,
                    parsed.minute,
                )
            return candidate

        if parsed.year == 1900:  # Format without a year, e.g. %d.%m
            parsed = parsed.replace(year=local_now.year)
            hour = parsed.hour if has_time else 9
            minute = parsed.minute if has_time else 0
            candidate = _make_aware(parsed.date(), hour, minute)
            # A past day means the user probably means next year; a past time
            # today is a genuine past time and is rejected by parse_when.
            if candidate <= now and parsed.date() < local_now.date():
                candidate = _make_aware(
                    parsed.date().replace(year=parsed.year + 1),
                    hour,
                    minute,
                )
            return candidate

        hour = parsed.hour if has_time else 9
        minute = parsed.minute if has_time else 0
        return _make_aware(parsed.date(), hour, minute)

    return None


def _make_aware(day, hour: int, minute: int) -> datetime:
    try:
        naive = datetime(day.year, day.month, day.day, hour, minute)
    except ValueError as exc:
        raise TimeParseError(
            "That date/time doesn't exist. Please check the values."
        ) from exc
    return naive.replace(tzinfo=TIMEZONE).astimezone(timezone.utc)
