import asyncio
import logging
import sys
from datetime import datetime, timezone

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.webhook.aiohttp_server import (
    SimpleRequestHandler,
    setup_application,
)

import keyboards as kb
from config import settings
from db import (
    get_users_for_monthly_traffic_reset,
    get_users_for_subscription_notices,
    init_db,
    mark_monthly_traffic_reset_done,
    mark_subscription_notice_sent,
)
from handlers import router
from remnawave import RemnawaveHTTPError, api


logger = logging.getLogger(__name__)
_subscription_notice_task: asyncio.Task | None = None
_monthly_traffic_reset_task: asyncio.Task | None = None


def _format_notice_expire(expire) -> str:
    if not expire:
        return "-"

    if isinstance(expire, str):
        try:
            expire = datetime.fromisoformat(
                expire.replace("Z", "+00:00")
            )
        except ValueError:
            return "-"

    if expire.tzinfo is None:
        expire = expire.replace(tzinfo=timezone.utc)

    return expire.astimezone(timezone.utc).strftime("%d.%m.%Y %H:%M")


def _build_subscription_notice_text(expire) -> str:
    expire_text = _format_notice_expire(expire)

    return (
        "⚠️ <b>Подписка скоро закончится</b>\n\n"
        f"Срок действия подписки: <b>{expire_text}</b>\n\n"
        "Продлите подписку, чтобы доступ не прервался."
    )


async def send_subscription_notices(bot: Bot) -> None:
    users = await asyncio.to_thread(
        get_users_for_subscription_notices
    )

    for user in users:
        telegram_id = user.get("telegram_id")

        if telegram_id is None:
            continue

        try:
            await bot.send_message(
                chat_id=telegram_id,
                text=_build_subscription_notice_text(
                    user.get("expire")
                ),
                parse_mode="HTML",
                reply_markup=kb.subscription_reminder_kb(),
            )
        except (TelegramBadRequest, TelegramForbiddenError):
            logger.info(
                "Subscription notice cannot be delivered to user_id=%s",
                telegram_id,
            )
            await asyncio.to_thread(
                mark_subscription_notice_sent,
                telegram_id,
            )
            continue
        except Exception:
            logger.exception(
                "Failed to send subscription notice to user_id=%s",
                telegram_id,
            )
            continue

        await asyncio.to_thread(
            mark_subscription_notice_sent,
            telegram_id,
        )


async def subscription_notice_loop(bot: Bot) -> None:
    while True:
        try:
            await send_subscription_notices(bot)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Subscription notice loop failed")

        await asyncio.sleep(60 * 60)


async def reset_monthly_traffic() -> None:
    now = datetime.now(
        timezone.utc
    )

    if now.day != 1:
        return

    reset_month = now.strftime("%Y-%m")

    while True:
        users = await asyncio.to_thread(
            get_users_for_monthly_traffic_reset,
            reset_month,
        )

        if not users:
            return

        for user in users:
            telegram_id = user.get("telegram_id")
            client_id = user.get("client_id")

            if telegram_id is None or not client_id:
                continue

            try:
                await asyncio.to_thread(
                    api.reset_user_traffic,
                    client_id,
                )
            except RemnawaveHTTPError as exc:
                if exc.status_code == 404:
                    logger.info(
                        "Remnawave user not found during traffic reset "
                        "telegram_id=%s client_id=%s",
                        telegram_id,
                        client_id,
                    )
                    await asyncio.to_thread(
                        mark_monthly_traffic_reset_done,
                        telegram_id,
                        reset_month,
                    )
                    continue

                logger.exception(
                    "Remnawave traffic reset failed "
                    "telegram_id=%s client_id=%s",
                    telegram_id,
                    client_id,
                )
                continue
            except Exception:
                logger.exception(
                    "Traffic reset failed "
                    "telegram_id=%s client_id=%s",
                    telegram_id,
                    client_id,
                )
                continue

            await asyncio.to_thread(
                mark_monthly_traffic_reset_done,
                telegram_id,
                reset_month,
            )


async def monthly_traffic_reset_loop() -> None:
    while True:
        try:
            await reset_monthly_traffic()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Monthly traffic reset loop failed")

        await asyncio.sleep(60 * 60)


async def on_startup(
    bot: Bot,
    dispatcher: Dispatcher,
) -> None:
    """Выполняется один раз при запуске приложения."""

    # init_db синхронная, поэтому запускаем её в отдельном потоке.
    await asyncio.to_thread(init_db)

    global _monthly_traffic_reset_task
    global _subscription_notice_task
    _subscription_notice_task = asyncio.create_task(
        subscription_notice_loop(bot)
    )
    _monthly_traffic_reset_task = asyncio.create_task(
        monthly_traffic_reset_loop()
    )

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

    global _monthly_traffic_reset_task
    global _subscription_notice_task
    if _subscription_notice_task:
        _subscription_notice_task.cancel()

        try:
            await _subscription_notice_task
        except asyncio.CancelledError:
            pass

        _subscription_notice_task = None

    if _monthly_traffic_reset_task:
        _monthly_traffic_reset_task.cancel()

        try:
            await _monthly_traffic_reset_task
        except asyncio.CancelledError:
            pass

        _monthly_traffic_reset_task = None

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
