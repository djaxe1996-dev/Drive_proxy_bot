import asyncio
import logging

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.webhook.aiohttp_server import (
    SimpleRequestHandler,
    setup_application,
)

from config import settings
from db import init_db
from handlers import router
from remnawave import api


logger = logging.getLogger(__name__)


async def on_startup(bot: Bot) -> None:
    await asyncio.to_thread(init_db)

    webhook_url = (
        f"{settings.webhook_base_url.rstrip('/')}"
        f"/{settings.webhook_path.lstrip('/')}"
    )

    await bot.set_webhook(
        url=webhook_url,
        secret_token=settings.webhook_secret,
        drop_pending_updates=False,
    )

    webhook_info = await bot.get_webhook_info()

    logger.info("Webhook установлен: %s", webhook_info.url)
    logger.info(
        "Ожидающих обновлений: %s",
        webhook_info.pending_update_count,
    )

    if webhook_info.last_error_message:
        logger.warning(
            "Последняя ошибка webhook: %s",
            webhook_info.last_error_message,
        )


async def on_shutdown(bot: Bot) -> None:
    await asyncio.to_thread(api.close)
    await bot.session.close()

    logger.info("Бот остановлен")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    bot = Bot(token=settings.bot_token)

    dp = Dispatcher()
    dp.include_router(router)

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    app = web.Application()

    SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=settings.webhook_secret,
    ).register(
        app,
        path=settings.webhook_path,
    )

    setup_application(
        app,
        dp,
        bot=bot,
    )

    web.run_app(
        app,
        host=settings.web_server_host,
        port=settings.web_server_port,
    )


if __name__ == "__main__":
    main()