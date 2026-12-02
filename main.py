"""Reminder bot entry point."""

from __future__ import annotations

import asyncio
import logging
from contextlib import suppress

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN, TIMEZONE_NAME
from database import init_db
from routers import delete, remind, start, view
from scheduler import reminder_loop

logger = logging.getLogger(__name__)


async def main() -> None:
    if not BOT_TOKEN:
        raise SystemExit(
            "BOT_TOKEN is missing.\n"
            "Copy .env.example to .env and put your bot token from @BotFather "
            "into BOT_TOKEN."
        )

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )

    await init_db()

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = Dispatcher(storage=MemoryStorage())
    dispatcher.include_routers(
        start.router,
        remind.router,
        view.router,
        delete.router,
    )

    scheduler_task = asyncio.create_task(reminder_loop(bot))
    logger.info("Bot starting (timezone: %s)", TIMEZONE_NAME)

    try:
        await dispatcher.start_polling(bot)
    finally:
        scheduler_task.cancel()
        with suppress(asyncio.CancelledError):
            await scheduler_task
        await bot.session.close()
        logger.info("Bot stopped")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot stopped.")
