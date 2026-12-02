"""Background task that delivers reminders when they are due."""

from __future__ import annotations

import asyncio
import logging

from aiogram import Bot
from aiogram.exceptions import (
    TelegramAPIError,
    TelegramBadRequest,
    TelegramForbiddenError,
)

from config import CHECK_INTERVAL
from database import get_due_reminders, mark_sent
from utils.formatting import escape

logger = logging.getLogger(__name__)


async def reminder_loop(bot: Bot) -> None:
    """Poll SQLite for due reminders and send them, forever."""
    logger.info("Reminder scheduler started (checking every %ss)", CHECK_INTERVAL)

    while True:
        try:
            await _deliver_due_reminders(bot)
        except asyncio.CancelledError:
            raise
        except Exception:  # keep the scheduler alive no matter what
            logger.exception("Unexpected error while checking reminders")

        await asyncio.sleep(CHECK_INTERVAL)


async def _deliver_due_reminders(bot: Bot) -> None:
    for reminder in await get_due_reminders():
        reminder_id = reminder["id"]

        try:
            await bot.send_message(
                reminder["chat_id"],
                f"⏰ <b>Reminder</b>\n\n{escape(reminder['message'])}",
            )
        except (TelegramForbiddenError, TelegramBadRequest) as exc:
            # The user blocked the bot or the chat no longer exists. Retrying
            # would loop forever, so mark it as handled.
            logger.warning("Dropping reminder #%s: %s", reminder_id, exc)
        except TelegramAPIError as exc:
            # Likely a temporary API/network problem; retry on the next pass.
            logger.warning(
                "Failed to send reminder #%s, will retry: %s", reminder_id, exc
            )
            continue
        except Exception:
            logger.exception("Failed to send reminder #%s", reminder_id)
            continue
        else:
            logger.info("Sent reminder #%s", reminder_id)

        await mark_sent(reminder_id)
