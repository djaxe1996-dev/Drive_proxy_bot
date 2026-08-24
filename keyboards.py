from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def main_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="👤 Профиль",
                    callback_data="menu:profile"
                ),
                InlineKeyboardButton(
                    text="📋 Подписка",
                    callback_data="menu:subscription"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🆘 Помощь",
                    callback_data="menu:help"
                ),
                InlineKeyboardButton(
                    text="📖 Инструкция",
                    callback_data="menu:info"
                ),
            ],
        ]
    )


def profile_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔑 Получить доступ", callback_data="profile:get_access")],
            [InlineKeyboardButton(text="✏️ Изменить email", callback_data="profile:change_email")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:main")],
        ]
    )


def apps_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Скачать с App Store",
                    url="https://apps.apple.com/ru/app/incy/id6756943388",
                )
            ],
            [
                InlineKeyboardButton(
                    text="Скачать с Google Play",
                    url="https://play.google.com/store/search?q=happ&c=apps&utm_source=emea_Med",
                )
            ],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:main")],
        ]
    )


def happ_import_kb(sub_url: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📲 Открыть в Happ", url=sub_url)],
            [InlineKeyboardButton(text="👤 Профиль", callback_data="menu:profile")],
        ]
    )


def subscription_reminder_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔄 Продлить подписку",
                    callback_data="subscription:extend",
                )
            ],
            [
                InlineKeyboardButton(
                    text="📋 Открыть подписку",
                    callback_data="menu:subscription",
                )
            ],
        ]
    )


def help_kb(support_contact: str) -> InlineKeyboardMarkup:
    support_url = support_contact
    if support_contact.startswith("@"):
        support_url = f"https://t.me/{support_contact[1:]}"

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💬 Написать в поддержку", url=support_url)],
            [
                InlineKeyboardButton(
                    text="🔗 Проблема с подпиской",
                    callback_data="help:subscription",
                ),
                InlineKeyboardButton(
                    text="🌐 Нет интернета",
                    callback_data="help:internet",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📱 Приложение не открывается",
                    callback_data="help:app",
                )
            ],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:main")],
        ]
    )


def back_to_help_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:help")],
        ]
    )

def subscription_kb(can_extend: bool = False) -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton(
                text="📱 Мои устройства",
                callback_data="subscription:devices",
            )
        ]
    ]

    if can_extend:
        keyboard.append(
            [
                InlineKeyboardButton(
                    text="🔄 Продлить подписку",
                    callback_data="subscription:extend",
                )
            ]
        )

    keyboard.append(
        [
            InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data="menu:main",
            )
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def devices_kb(device_limit: int = 1) -> InlineKeyboardMarkup:
    rows = []

    if device_limit < 2:
        rows.append([
            InlineKeyboardButton(text="➕ Добавить устройство", callback_data="devices:add")
        ])

    if device_limit > 1:
        rows.append([
            InlineKeyboardButton(text="➖ Удалить устройство", callback_data="devices:remove")
        ])

    rows.append([
        InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:subscription")
    ])

    return InlineKeyboardMarkup(inline_keyboard=rows)
