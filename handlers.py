import asyncio
import logging
from datetime import datetime, timezone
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

    status_text = "🟢 Активна" if status == "active" else "🔴 Не активна"

    expire_text, time_left, _ = format_expire(expire)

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
        "📱 <b>Лимит устройств:</b> 1/1\n"
        "📊 <b>Трафик:</b> Без ограничений\n\n"
        "🔗 <b>Ссылка подписки:</b>\n"
        f"<code>{subscription_url}</code>\n\n"
        "📱 <b>Подключенные устройства:</b>\n"
        "• Пока нет данных"
    )

    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=kb.subscription_kb(),
    )

    await callback.answer()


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


    try:
        access = await asyncio.to_thread(
            api.provision_access,
            telegram_id=user_id,
            days=settings.access_days,
            existing_user_uuid=user.get("client_id"),
            existing_subscription_url=user.get("link"),
        )
    except RemnawaveError:
        await status_msg.delete()
        logger.exception("Remnawave provisioning failed for user_id=%s", user_id)

        await callback.answer()
        return

    subscription_path = normalize_subscription_link(access["subscription_url"])
    subscription_url = build_subscription_url(subscription_path)

    await asyncio.to_thread(
        activate_user,
        user_id=user_id,
        client_id=access["user_uuid"],
        link=subscription_path,
        days=settings.access_days,
        expire_at=access.get("expire_at"),
    )

    await status_msg.delete()

    await callback.message.answer(
        "✅ <b>Доступ выдан.</b>\n\n"
        f"⏳ Срок: {settings.access_days} дней\n\n"
        "🔗 <b>Ваша ссылка подписки:</b>\n"
        f"<code>{subscription_url}</code>",
        parse_mode="HTML",
        reply_markup=kb.happ_import_kb(subscription_url),
    )

    await callback.answer()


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

    device_limit = user.get("device_limit") or 1

    text = (
        "📱 <b>Мои устройства</b>\n\n"
        f"🔢 <b>Лимит устройств:</b> {device_limit}/2\n\n"
        "📲 <b>Подключенные устройства:</b>\n"
        "• Пока нет данных\n\n"
        "Устройства привязываются автоматически после добавления подписки в Happ."
    )

    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=kb.devices_kb(device_limit),
    )

    await callback.answer()