"""Shared UI helpers for listing and deleting reminders."""

from __future__ import annotations

from typing import Any

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from database import from_iso, get_reminders_for_user
from utils.formatting import (
    escape,
    format_local,
    format_local_short,
    humanize_delta,
    truncate,
)

PAGE_SIZE = 8


async def build_reminders_page(
    user_id: int,
    page: int = 0,
) -> tuple[str, InlineKeyboardMarkup | None]:
    """Build the text and inline keyboard for one page of a user's reminders."""
    reminders: list[dict[str, Any]] = await get_reminders_for_user(user_id)

    if not reminders:
        return (
            "📭 You have no upcoming reminders.\n\n"
            "Use /remind to create one.",
            None,
        )

    total_pages = max(1, (len(reminders) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(max(page, 0), total_pages - 1)
    start = page * PAGE_SIZE
    visible = reminders[start : start + PAGE_SIZE]

    lines = [
        f"🗓 <b>Your reminders</b> — {len(reminders)} total "
        f"(page {page + 1}/{total_pages})",
        "",
    ]
    for reminder in visible:
        when = from_iso(reminder["remind_at"])
        lines.append(
            f"<b>#{reminder['id']}</b> · {format_local(when)} · "
            f"<i>{humanize_delta(when)}</i>"
        )
        lines.append(escape(truncate(reminder["message"], 160)))
        lines.append("")

    lines.append("<i>Tap a reminder button below to delete it.</i>")

    rows: list[list[InlineKeyboardButton]] = []
    for reminder in visible:
        when = from_iso(reminder["remind_at"])
        label = (
            f"🗑 #{reminder['id']} · {format_local_short(when)} · "
            f"{truncate(reminder['message'], 24)}"
        )
        rows.append(
            [
                InlineKeyboardButton(
                    text=label[:64],
                    callback_data=f"rm:del:{reminder['id']}:{page}",
                )
            ]
        )

    navigation: list[InlineKeyboardButton] = []
    if page > 0:
        navigation.append(
            InlineKeyboardButton(text="◀️ Previous", callback_data=f"rm:page:{page - 1}")
        )
    if page < total_pages - 1:
        navigation.append(
            InlineKeyboardButton(text="Next ▶️", callback_data=f"rm:page:{page + 1}")
        )
    if navigation:
        rows.append(navigation)

    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows)


async def safe_edit(
    message: Message,
    text: str,
    markup: InlineKeyboardMarkup | None,
) -> None:
    """Edit a message, ignoring Telegram's harmless 'not modified' error."""
    try:
        await message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest as exc:
        if "message is not modified" not in str(exc):
            raise


def callback_message(callback: CallbackQuery) -> Message | None:
    """Return the callback's message when it is editable."""
    return callback.message if isinstance(callback.message, Message) else None
