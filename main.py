import asyncio
import logging

from aiogram import Bot, Dispatcher

from config import settings
from db import init_db
from handlers import router
from remnawave import api


async def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    await asyncio.to_thread(init_db)
    dp = Dispatcher()
    dp.include_router(router)

    try:
        async with Bot(token=settings.bot_token) as bot:
            await dp.start_polling(bot)
    finally:
        await asyncio.to_thread(api.close)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
