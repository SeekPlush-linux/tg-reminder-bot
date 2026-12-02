"""Greeting and help commands."""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from utils.formatting import escape

router = Router(name="start")

HELP_TEXT = (
    "🤖 <b>Reminder Bot</b>\n\n"
    "I can send you a message at a time you choose.\n\n"
    "<b>Commands</b>\n"
    "/remind — create a new reminder\n"
    "/view — show your upcoming reminders\n"
    "/delete — pick a reminder to delete\n"
    "/delete &lt;id&gt; — delete a reminder by its number\n"
    "/cancel — cancel reminder creation\n"
    "/help — show this message\n\n"
    "<b>Time examples</b>\n"
    "• <code>10m</code> — in 10 minutes\n"
    "• <code>2h 30m</code> — in 2 hours 30 minutes\n"
    "• <code>1d</code> — in 1 day\n"
    "• <code>18:00</code> — today or tomorrow at 18:00\n"
    "• <code>tomorrow 09:00</code>\n"
    "• <code>24.12.2026 18:00</code>\n"
    "• <code>2026-12-24 18:00</code>"
)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    name = escape(message.from_user.first_name) if message.from_user else "there"
    await message.answer(
        f"👋 Hi <b>{name}</b>! I'll remind you about anything you want.\n\n"
        "Use /remind to create a reminder, /view to see them, and "
        "/delete to remove one.\n\n"
        "Send /help for examples.",
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT)
