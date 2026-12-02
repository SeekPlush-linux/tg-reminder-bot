"""The /remind conversation, driven by FSM states."""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from database import add_reminder
from utils.formatting import escape, format_local, humanize_delta
from utils.timeparse import TimeParseError, parse_when

router = Router(name="remind")

MAX_MESSAGE_LENGTH = 1000


class ReminderForm(StatesGroup):
    waiting_for_message = State()
    waiting_for_time = State()


def _not_a_command(message: Message) -> bool:
    """Let commands pass through to their own handlers while in a state."""
    return not (message.text or "").startswith("/")


@router.message(Command("remind"))
async def cmd_remind(message: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(ReminderForm.waiting_for_message)
    await message.answer(
        "📝 What should the reminder say?\n\n"
        "Send the text of your reminder, or /cancel to abort."
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    active = await state.get_state()
    await state.clear()
    if active is None:
        await message.answer("There is no reminder being created right now.")
    else:
        await message.answer("❌ Reminder creation cancelled.")


@router.message(ReminderForm.waiting_for_message, _not_a_command)
async def process_reminder_message(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()

    if not text:
        await message.answer(
            "Please send the reminder as text, or /cancel to abort."
        )
        return

    if len(text) > MAX_MESSAGE_LENGTH:
        await message.answer(
            f"That message is too long ({len(text)} characters). "
            f"Please keep it under {MAX_MESSAGE_LENGTH} characters."
        )
        return

    await state.update_data(reminder_message=text)
    await state.set_state(ReminderForm.waiting_for_time)
    await message.answer(
        "⏰ When should I remind you?\n\n"
        "<b>Relative:</b> <code>10m</code>, <code>2h 30m</code>, <code>1d</code>\n"
        "<b>Date &amp; time:</b> <code>24.12.2026 18:00</code>, "
        "<code>2026-12-24 18:00</code>\n"
        "<b>Time today/tomorrow:</b> <code>18:00</code>, "
        "<code>tomorrow 09:00</code>\n\n"
        "A date without a time means 09:00.\n"
        "Send /cancel to abort."
    )


@router.message(ReminderForm.waiting_for_time, _not_a_command)
async def process_reminder_time(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    reminder_message = data.get("reminder_message")

    if not reminder_message:
        await state.clear()
        await message.answer(
            "Something went wrong and your reminder text was lost. "
            "Please start again with /remind."
        )
        return

    try:
        remind_at = parse_when(message.text or "")
    except TimeParseError as exc:
        await message.answer(f"⚠️ {exc}\n\nPlease send a new time, or /cancel.")
        return

    reminder_id = await add_reminder(
        user_id=message.from_user.id,
        chat_id=message.chat.id,
        message=reminder_message,
        remind_at=remind_at,
    )

    await state.clear()
    await message.answer(
        f"✅ <b>Reminder #{reminder_id} set</b>\n"
        f"🕒 {format_local(remind_at)} ({humanize_delta(remind_at)})\n\n"
        f"<i>{escape(reminder_message)}</i>\n\n"
        "Use /view to see all your reminders."
    )

