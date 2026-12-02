"""The /delete command and inline delete buttons."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message

from database import delete_reminder
from utils.ui import build_reminders_page, callback_message, safe_edit

router = Router(name="delete")

DELETE_USAGE = (
    "Usage: <code>/delete</code> to pick a reminder, or "
    "<code>/delete &lt;id&gt;</code> to delete one directly."
)


@router.message(Command("delete"))
async def cmd_delete(message: Message, command: CommandObject) -> None:
    user_id = message.from_user.id
    args = (command.args or "").strip()

    if not args:
        text, markup = await build_reminders_page(user_id, page=0)
        await message.answer(text, reply_markup=markup)
        return

    token = args.split()[0].lstrip("#")
    try:
        reminder_id = int(token)
    except ValueError:
        await message.answer(f"❓ {token!r} is not a reminder number.\n\n{DELETE_USAGE}")
        return

    if await delete_reminder(reminder_id, user_id):
        await message.answer(f"🗑 Reminder #{reminder_id} deleted.")
    else:
        await message.answer(
            f"❓ I couldn't find reminder #{reminder_id}.\n\n"
            "Use /view to see your reminders and their numbers."
        )


@router.callback_query(F.data.startswith("rm:del:"))
async def delete_reminder_callback(callback: CallbackQuery) -> None:
    parts = (callback.data or "").split(":")
    try:
        reminder_id = int(parts[2])
        page = int(parts[3])
    except (IndexError, ValueError):
        await callback.answer("Invalid button.", show_alert=True)
        return

    deleted = await delete_reminder(reminder_id, callback.from_user.id)

    target = callback_message(callback)
    if target is None:
        await callback.answer(
            "Reminder deleted." if deleted else "Reminder not found.",
            show_alert=True,
        )
        return

    text, markup = await build_reminders_page(callback.from_user.id, page)
    await safe_edit(target, text, markup)
    await callback.answer(
        "🗑 Reminder deleted." if deleted else "Reminder not found."
    )
