import asyncio
import logging
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from subscription import can_extend_subscription

import keyboards as kb
from config import settings
from db import (
    activate_user,
    add_user,
    can_get_subscription,
    check_subscription,
    extend_subscription,
    get_user,
    set_email,
)
from remnawave import RemnawaveError, api
from states import RegisterState
from utils import is_valid_email


router = Router()
logger = logging.getLogger(__name__)


def normalize_subscription_link(link: str | None) -> str:
    if not link:
        return "-"

    if link.startswith("http://") or link.startswith("https://"):
        parsed = urlparse(link)
        return parsed.path.lstrip("/")

    return link.lstrip("/")


def build_subscription_url(path: str) -> str:
    if not path:
        return "-"

    if path.startswith("http://") or path.startswith("https://"):
        return path

    base_url = settings.remnawave_subscription_base_url.rstrip("/")
    return f"{base_url}/{path.lstrip('/')}"


def format_expire(expire) -> tuple[str, str, int]:
    if not expire:
        return "-", "-", 0

    if isinstance(expire, str):
        try:
            expire = datetime.fromisoformat(
                expire.replace("Z", "+00:00")
            )
        except ValueError:
            return "-", "-", 0

    if expire.tzinfo is None:
        expire = expire.replace(tzinfo=timezone.utc)

    now = datetime.now(timezone.utc)
    delta = expire - now

    if delta.total_seconds() > 0:
        days = delta.days
        hours, remainder = divmod(delta.seconds, 3600)
        minutes, _ = divmod(remainder, 60)
        time_left = f"{days} д. {hours} ч. {minutes} мин."
    else:
        days = 0
        time_left = "Подписка истекла"

    expire_text = expire.strftime("%d.%m.%Y %H:%M")
    return expire_text, time_left, days


def build_profile_text(user: dict) -> str:
    expire = user.get("expire")
    expire_text, _, days_left = format_expire(expire)

    status = user.get("status")

    if status == "active":
        status_text = "🟢 Активна"
    elif expire and days_left <= 0:
        status_text = "🔴 Истекла"
    else:
        status_text = "⚪ Не активирована"

    warning = ""

    if 1 <= days_left <= 3:
        warning = (
            "\n\n⚠️ <b>Подписка скоро закончится</b>\n"
            f"Осталось дней: <b>{days_left}</b>"
        )

    return (
        "👤 <b>Профиль</b>\n\n"
        f"📧 <b>Email:</b> {user.get('email') or 'не указан'}\n\n"
        f"📦 <b>Тип подписки:</b> Бесплатная\n"
        f"📊 <b>Статус подписки:</b> {status_text}\n"
        f"⏳ <b>Осталось дней:</b> {days_left}\n"
        f"📅 <b>Действует до:</b> {expire_text}"
        f"{warning}"
    )


async def load_user(user_id: int) -> dict | None:
    await asyncio.to_thread(add_user, user_id)

    user = await asyncio.to_thread(get_user, user_id)
    if not user:
        return None

    return await asyncio.to_thread(check_subscription, user)


async def show_main_menu(target: Message | CallbackQuery, text: str | None = None) -> None:
    menu_text = text or "Добро пожаловать!\n\n⬇️ Выберите нужный раздел:"

    if isinstance(target, CallbackQuery):
        await target.message.edit_text(menu_text, reply_markup=kb.main_kb())
        await target.answer()
        return

    await target.answer(menu_text, reply_markup=kb.main_kb())


async def show_profile(target: Message | CallbackQuery) -> None:
    user = await load_user(target.from_user.id)

    if not user:
        if isinstance(target, CallbackQuery):
            try:
                await target.answer()
            except Exception:
                pass
        return

    text = build_profile_text(user)

    if isinstance(target, CallbackQuery):
        # Сразу отвечаем на callback, чтобы он не протух
        try:
            await target.answer()
        except Exception:
            pass

        await target.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=kb.profile_kb(),
        )
    else:
        await target.answer(
            text,
            parse_mode="HTML",
            reply_markup=kb.profile_kb(),
        )


async def show_help_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "🆘 Помощь\n\nВыберите, с чем у вас проблема:",
        reply_markup=kb.help_kb(settings.support_contact),
    )
    await callback.answer()


@router.callback_query(F.data == "devices:add")
async def add_device_callback(callback: CallbackQuery) -> None:
    await callback.answer(
        "Устройство добавляется автоматически после импорта подписки в Happ.",
        show_alert=True,
    )


@router.callback_query(F.data == "devices:remove")
async def remove_device_callback(callback: CallbackQuery) -> None:
    await callback.answer(
        "Удаление устройств доступно в Mini App в разделе подписки.",
        show_alert=True,
    )


async def show_info_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "📖 Инструкция\n\n"
        "1. 📲 Установите приложение Happ Plus в App Store или Google Play.\n"
        "2. 🔑 Получите доступ в разделе профиля.\n"
        "3. 🔗 Импортируйте подписку по ссылке.\n"
        "4. 🌐 Подключитесь к нужному серверу.\n"
        "5. ✅ Готово.",
        reply_markup=kb.apps_kb(),
    )
    await callback.answer()


async def save_email(message: Message, state: FSMContext) -> None:
    email = (message.text or "").strip().lower()

    if not is_valid_email(email):
        await message.answer(
            "⚠️ Введите корректный email, например name@example.com"
        )
        return

    ok, text = await asyncio.to_thread(set_email, message.from_user.id, email)

    if not ok:
        await message.answer(text)
        return

    await state.clear()

    await message.answer(
        f"✅ Email сохранён: <b>{email}</b>\n\n"
        "Теперь вы можете получить подписку в разделе «👤 Профиль».",
        parse_mode="HTML",
        reply_markup=kb.main_kb(),
    )


@router.message(CommandStart())
async def start_handler(message: Message, state: FSMContext) -> None:
    await asyncio.to_thread(add_user, message.from_user.id)
    await state.clear()
    await show_main_menu(message)


@router.message(RegisterState.waiting_email)
async def email_handler(message: Message, state: FSMContext) -> None:
    await save_email(message, state)


@router.callback_query(F.data == "menu:main")
async def main_menu_callback(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await show_main_menu(callback, "🏠 Главное меню\n\n⬇️ Выберите нужный раздел:")


@router.callback_query(F.data == "menu:profile")
async def profile_callback(callback: CallbackQuery) -> None:
    await show_profile(callback)


@router.callback_query(F.data == "menu:subscription")
async def subscription_menu(callback: CallbackQuery) -> None:
    user = await load_user(callback.from_user.id)

    if not user:
        await callback.answer()
        return

    status = user.get("status")
    expire = user.get("expire")
    link = user.get("link")
    device_count = 0
    device_limit = 1

    if user.get("client_id"):
        try:
            remnawave_user = await asyncio.to_thread(
                api.get_user_stats,
                user["client_id"],
            )

            remnawave_status = str(
                remnawave_user.get("status") or ""
            ).upper()

            if remnawave_status:
                status = (
                    "active"
                    if remnawave_status == "ACTIVE"
                    else "inactive"
                )

            expire = remnawave_user.get("expire_at") or expire
            link = remnawave_user.get("subscription_url") or link
            device_count = int(remnawave_user.get("device_count") or 0)
            device_limit = int(remnawave_user.get("device_limit") or 1)

        except RemnawaveError:
            logger.warning(
                "Failed to load Remnawave stats for subscription menu user_id=%s",
                callback.from_user.id,
            )

    status_text = "🟢 Активна" if status == "active" else "🔴 Не активна"

    expire_text, time_left, _ = format_expire(expire)
    can_extend, _ = can_extend_subscription(expire)

    subscription_url = (
        build_subscription_url(link)
        if link
        else "Подписка ещё не создана"
    )

    text = (
        "📋 <b>Моя подписка</b>\n\n"
        f"📊 <b>Статус:</b> {status_text}\n"
        f"📅 <b>Действует до:</b> {expire_text}\n"
        f"⏳ <b>До окончания:</b> {time_left}\n\n"
        "🌐 <b>Локация:</b>\n"
        "• Германия 🇩🇪\n"
        "• Финляндия 🇫🇮\n\n"
        f"📱 <b>Лимит устройств:</b> {device_count}/{device_limit}\n"
        "📊 <b>Трафик:</b> Без ограничений\n\n"
        "🔗 <b>Ссылка подписки:</b>\n"
        f"<code>{subscription_url}</code>\n\n"
        "📱 <b>Подключенные устройства:</b>\n"
        "• Пока нет данных"
    )

    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=kb.subscription_kb(can_extend=can_extend),
    )

    await callback.answer()


@router.callback_query(F.data == "subscription:extend")
async def extend_subscription_callback(callback: CallbackQuery) -> None:
    user_id = callback.from_user.id
    user = await load_user(user_id)

    if not user:
        await callback.answer("Пользователь не найден. Нажмите /start", show_alert=True)
        return

    allowed, reason = can_extend_subscription(user.get("expire"))

    if not allowed:
        await callback.answer(reason, show_alert=True)
        return

    await callback.answer()
    status_msg = await callback.message.answer(
        "⏳ Продлеваем подписку, это может занять несколько секунд..."
    )

    now = datetime.now(timezone.utc)
    expire = user.get("expire")

    if expire and expire.tzinfo is None:
        expire = expire.replace(tzinfo=timezone.utc)

    base_expire = expire if expire and expire > now else now
    new_expire = base_expire + timedelta(days=settings.access_days)

    try:
        access = await asyncio.to_thread(
            api.provision_access,
            telegram_id=user_id,
            days=settings.access_days,
            existing_user_uuid=user.get("client_id"),
            existing_subscription_url=user.get("link"),
            expire_at=new_expire,
        )
    except RemnawaveError:
        logger.exception("Remnawave renewal failed for user_id=%s", user_id)

        await status_msg.edit_text(
            "⚠️ Не удалось продлить подписку. Попробуйте позже или напишите в поддержку."
        )
        return

    subscription_path = normalize_subscription_link(access["subscription_url"])
    subscription_url = build_subscription_url(subscription_path)

    try:
        await asyncio.to_thread(
            extend_subscription,
            user_id=user_id,
            days=settings.access_days,
            client_id=access.get("user_uuid") or user.get("client_id"),
            link=subscription_path,
            expire_at=access.get("expire_at") or new_expire,
        )
    except Exception:
        logger.exception("Subscription renewal save failed for user_id=%s", user_id)

        await status_msg.edit_text(
            "⚠️ Подписка продлена, но не удалось сохранить новый срок в боте. "
            "Напишите в поддержку."
        )
        return

    expire_text, _, _ = format_expire(access.get("expire_at") or new_expire)

    await status_msg.edit_text(
        "✅ <b>Подписка продлена.</b>\n\n"
        f"📅 Действует до: {expire_text}\n\n"
        "🔗 <b>Ссылка подписки:</b>\n"
        f"<code>{subscription_url}</code>",
        parse_mode="HTML",
        reply_markup=kb.happ_import_kb(subscription_url),
    )


@router.callback_query(F.data == "menu:help")
async def help_callback(callback: CallbackQuery) -> None:
    await show_help_menu(callback)


@router.callback_query(F.data == "menu:info")
async def info_callback(callback: CallbackQuery) -> None:
    await show_info_menu(callback)


@router.callback_query(F.data == "profile:change_email")
async def change_email_callback(callback: CallbackQuery, state: FSMContext) -> None:
    await asyncio.to_thread(add_user, callback.from_user.id)

    await state.set_state(RegisterState.waiting_email)

    await callback.message.answer(
        "✉️ Введите новый email:"
    )

    await callback.answer()


@router.callback_query(F.data == "profile:get_access")
async def get_access_callback(callback: CallbackQuery, state: FSMContext) -> None:
    user_id = callback.from_user.id

    user = await load_user(user_id)

    if not user:
        await callback.answer()
        return

    if not user.get("email"):
        await callback.message.edit_text(
            "✉️ <b>Перед получением подписки укажите ваш email.</b>\n\n"
            "Email нужен для восстановления доступа и обращения в поддержку.\n\n"
            "Введите ваш email:",
            parse_mode="HTML",
        )
        await state.set_state(RegisterState.waiting_email)
        await callback.answer()
        return

    allowed, reason = can_get_subscription(user)

    if not allowed:
        await callback.answer(reason, show_alert=True)
        return

    if user.get("status") == "active":
        expire = user.get("expire")
        expire_text, _, _ = format_expire(expire)

        subscription_url = (
            build_subscription_url(user.get("link"))
            if user.get("link")
            else "-"
        )

        await callback.message.answer(
            "✅ У вас уже есть доступ.\n\n"
            f"⏳ До: {expire_text}\n\n"
            "🔗 Ссылка подписки:\n"
            f"<code>{subscription_url}</code>",
            parse_mode="HTML",
            reply_markup=kb.profile_kb(),
        )

        await callback.answer()
        return

    await callback.answer()
    status_msg = await callback.message.answer(
        "⏳ Выдаем доступ, это может занять несколько секунд..."
    )

    try:
        access = await asyncio.to_thread(
            api.provision_access,
            telegram_id=user_id,
            days=settings.access_days,
            existing_user_uuid=user.get("client_id"),
            existing_subscription_url=user.get("link"),
        )
    except RemnawaveError:
        logger.exception("Remnawave provisioning failed for user_id=%s", user_id)

        await status_msg.edit_text(
            "⚠️ Не удалось выдать подписку. Попробуйте позже или напишите в поддержку."
        )
        return

    subscription_path = normalize_subscription_link(access["subscription_url"])
    subscription_url = build_subscription_url(subscription_path)

    try:
        await asyncio.to_thread(
            activate_user,
            user_id=user_id,
            client_id=access["user_uuid"],
            link=subscription_path,
            days=settings.access_days,
            expire_at=access.get("expire_at"),
        )
    except Exception:
        logger.exception("Subscription activation failed for user_id=%s", user_id)

        await status_msg.edit_text(
            "⚠️ Подписка создана, но не удалось сохранить ее в боте. "
            "Напишите в поддержку."
        )
        return

    await status_msg.edit_text(
        "✅ <b>Доступ выдан.</b>\n\n"
        f"⏳ Срок: {settings.access_days} дней\n\n"
        "🔗 <b>Ваша ссылка подписки:</b>\n"
        f"<code>{subscription_url}</code>",
        parse_mode="HTML",
        reply_markup=kb.happ_import_kb(subscription_url),
    )


@router.callback_query(F.data == "help:subscription")
async def help_subscription_callback(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "🔗 Проблема с подпиской\n\n"
        "• Проверьте, что ссылка подписки скопирована полностью.\n"
        "• Попробуйте импортировать ссылку вручную.\n"
        "• Если не помогло, напишите в поддержку.",
        reply_markup=kb.back_to_help_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "help:internet")
async def help_internet_callback(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "🌐 Нет интернета\n\n"
        "• Переподключитесь к сети.\n"
        "• Выберите другой сервер в приложении.\n"
        "• Проверьте, активна ли подписка.",
        reply_markup=kb.back_to_help_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "help:app")
async def help_app_callback(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "📱 Приложение не открывается\n\n"
        "• Обновите Happ Plus до последней версии.\n"
        "• Попробуйте открыть ссылку подписки вручную.\n"
        "• Если не помогло, напишите в поддержку.",
        reply_markup=kb.back_to_help_kb(),
    )
    await callback.answer()


@router.message()
async def unknown_message_handler(message: Message, state: FSMContext) -> None:
    if await state.get_state() == RegisterState.waiting_email.state:
        await save_email(message, state)
        return


@router.callback_query(F.data == "subscription:devices")
async def devices_menu(callback: CallbackQuery) -> None:
    user = await load_user(callback.from_user.id)

    if not user:
        await callback.answer()
        return

    device_count = 0
    device_limit = 1
    devices_text = "• Пока нет данных"

    if user.get("client_id"):
        try:
            remnawave_user = await asyncio.to_thread(
                api.get_user_stats,
                user["client_id"],
            )
            device_count = int(remnawave_user.get("device_count") or 0)
            device_limit = int(remnawave_user.get("device_limit") or 1)
            remnawave_user_id = remnawave_user.get("id")

            if remnawave_user_id:
                raw_devices = await asyncio.to_thread(
                    api.get_user_devices,
                    remnawave_user_id,
                )

                device_rows = []

                for index, device in enumerate(raw_devices[:10], start=1):
                    if not isinstance(device, dict):
                        continue

                    platform = (
                        device.get("platform")
                        or device.get("devicePlatform")
                        or "Неизвестное устройство"
                    )
                    model = device.get("deviceModel") or device.get("model") or ""
                    hwid = device.get("hwid") or device.get("deviceHwid") or "-"
                    label = f"{platform} {model}".strip()
                    device_rows.append(f"{index}. {label} — <code>{hwid}</code>")

                if device_rows:
                    devices_text = "\n".join(device_rows)

        except RemnawaveError:
            logger.warning(
                "Failed to load Remnawave devices for user_id=%s",
                callback.from_user.id,
            )
            devices_text = "• Не удалось получить устройства из Remnawave"

    text = (
        "📱 <b>Мои устройства</b>\n\n"
        f"🔢 <b>Лимит устройств:</b> {device_count}/{device_limit}\n\n"
        "📲 <b>Подключенные устройства:</b>\n"
        f"{devices_text}\n\n"
        "Устройства привязываются автоматически после добавления подписки в Happ."
    )

    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=kb.devices_kb(device_limit),
    )

    await callback.answer()
