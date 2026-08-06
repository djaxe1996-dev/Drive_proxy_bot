import asyncio
import logging
import sys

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


async def on_startup(
    bot: Bot,
    dispatcher: Dispatcher,
) -> None:
    """Выполняется один раз при запуске приложения."""

    # init_db синхронная, поэтому запускаем её в отдельном потоке.
    await asyncio.to_thread(init_db)

    webhook_url = (
        f"{settings.webhook_base_url.rstrip('/')}"
        f"/{settings.webhook_path.lstrip('/')}"
    )

    await bot.set_webhook(
        url=webhook_url,
        secret_token=settings.webhook_secret,
        drop_pending_updates=False,
        allowed_updates=dispatcher.resolve_used_update_types(),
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
    """Выполняется при остановке приложения."""

    try:
        # Remnawave использует синхронный httpx.Client.
        await asyncio.to_thread(api.close)
        logger.info("HTTP-клиент Remnawave закрыт")
    except Exception:
        logger.exception("Ошибка при закрытии Remnawave API")

    try:
        await bot.session.close()
        logger.info("Сессия Telegram закрыта")
    except Exception:
        logger.exception("Ошибка при закрытии Telegram-сессии")

    # Webhook намеренно не удаляем.
    # При перезапуске контейнера Telegram продолжит использовать тот же адрес.
    logger.info("Бот остановлен")


async def health_check(_: web.Request) -> web.Response:
    """Проверка доступности веб-сервера."""

    return web.json_response(
        {
            "status": "ok",
            "service": "driveproxy_bot",
        }
    )


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stdout,
    )

    bot = Bot(token=settings.bot_token)

    dispatcher = Dispatcher()
    dispatcher.include_router(router)

    dispatcher.startup.register(on_startup)
    dispatcher.shutdown.register(on_shutdown)

    app = web.Application()

    app.router.add_get("/", health_check)
    app.router.add_get("/health", health_check)

    webhook_handler = SimpleRequestHandler(
        dispatcher=dispatcher,
        bot=bot,
        secret_token=settings.webhook_secret,
        handle_in_background=True,
    )

    webhook_handler.register(
        app,
        path=settings.webhook_path,
    )

    setup_application(
        app,
        dispatcher,
        bot=bot,
    )

    logger.info(
        "Запуск веб-сервера на %s:%s",
        settings.web_server_host,
        settings.web_server_port,
    )

    web.run_app(
        app,
        host=settings.web_server_host,
        port=settings.web_server_port,
    )


if __name__ == "__main__":
    main()