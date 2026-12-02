"""The /view command and reminder-list pagination."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from utils.ui import build_reminders_page, callback_message, safe_edit

router = Router(name="view")


@router.message(Command("view", "list"))
async def cmd_view(message: Message) -> None:
    text, markup = await build_reminders_page(message.from_user.id, page=0)
    await message.answer(text, reply_markup=markup)


@router.callback_query(F.data.startswith("rm:page:"))
async def paginate_reminders(callback: CallbackQuery) -> None:
    try:
        page = int(callback.data.split(":")[2])
    except (AttributeError, IndexError, ValueError):
        page = 0

    target = callback_message(callback)
    if target is None:
        await callback.answer(
            "This list is too old to update. Send /view again.",
            show_alert=True,
        )
        return

    text, markup = await build_reminders_page(callback.from_user.id, page)
    await safe_edit(target, text, markup)
    await callback.answer()
