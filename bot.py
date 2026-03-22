import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import settings
from database.db import async_session, init_db
from handlers import about, booking, catalog, my_bookings, start
from handlers.admin import add_session, broadcast, clients, manage_categories, manage_sessions, panel, stats
from middlewares.db_middleware import DbSessionMiddleware

logger = logging.getLogger(__name__)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s: %(message)s",
    )

    logger.info("Initialising database...")
    await init_db()

    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Middleware — инжектит AsyncSession во все хэндлеры
    dp.update.middleware(DbSessionMiddleware(session_pool=async_session))

    # Порядок важен: более специфичные роутеры регистрируются первыми
    dp.include_router(start.router)
    dp.include_router(catalog.router)
    dp.include_router(booking.router)
    dp.include_router(my_bookings.router)
    dp.include_router(about.router)
    # Админ-роутеры
    dp.include_router(panel.router)
    dp.include_router(add_session.router)
    dp.include_router(manage_sessions.router)
    dp.include_router(clients.router)
    dp.include_router(manage_categories.router)
    dp.include_router(broadcast.router)
    dp.include_router(stats.router)

    logger.info("Bot is starting...")
    try:
        await dp.start_polling(bot, drop_pending_updates=True)
    finally:
        await bot.session.close()
        logger.info("Bot stopped.")


if __name__ == "__main__":
    asyncio.run(main())
