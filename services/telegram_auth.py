from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass
from time import time
from urllib.parse import parse_qsl

from config import settings


class TelegramAuthError(Exception):
    """Ошибка проверки Telegram Mini App initData."""


@dataclass(frozen=True)
class TelegramUserData:
    id: int
    first_name: str | None
    last_name: str | None
    username: str | None
    language_code: str | None
    photo_url: str | None


def validate_telegram_init_data(
    init_data: str,
    *,
    max_age_seconds: int = 3600,
) -> TelegramUserData:
    """
    Проверяет Telegram.WebApp.initData.

    Важно: на backend нужно передавать именно raw initData,
    а не initDataUnsafe.
    """

    if not init_data:
        raise TelegramAuthError(
            "Telegram initData отсутствует"
        )

    pairs = parse_qsl(
        init_data,
        keep_blank_values=True,
        strict_parsing=False,
    )
    data = dict(pairs)

    received_hash = data.pop("hash", None)

    if not received_hash:
        raise TelegramAuthError(
            "В initData отсутствует hash"
        )

    # signature не участвует в HMAC-проверке через bot token.
    # Это поле используется в отдельной third-party Ed25519-проверке.
    data.pop("signature", None)

    auth_date_raw = data.get("auth_date")

    if not auth_date_raw:
        raise TelegramAuthError(
            "В initData отсутствует auth_date"
        )

    try:
        auth_date = int(auth_date_raw)
    except (TypeError, ValueError) as exc:
        raise TelegramAuthError(
            "Некорректный auth_date"
        ) from exc

    now = int(time())

    if auth_date > now + 60:
        raise TelegramAuthError(
            "Некорректное время Telegram initData"
        )

    if now - auth_date > max_age_seconds:
        raise TelegramAuthError(
            "Telegram initData устарел"
        )

    data_check_string = "\n".join(
        f"{key}={value}"
        for key, value in sorted(data.items())
    )

    secret_key = hmac.new(
        key=b"WebAppData",
        msg=settings.bot_token.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).digest()

    calculated_hash = hmac.new(
        key=secret_key,
        msg=data_check_string.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(
        calculated_hash,
        received_hash,
    ):
        raise TelegramAuthError(
            "Недействительная подпись Telegram"
        )

    user_raw = data.get("user")

    if not user_raw:
        raise TelegramAuthError(
            "Telegram не передал данные пользователя"
        )

    try:
        user_data = json.loads(user_raw)
    except json.JSONDecodeError as exc:
        raise TelegramAuthError(
            "Некорректные данные Telegram пользователя"
        ) from exc

    telegram_id = user_data.get("id")

    if telegram_id is None:
        raise TelegramAuthError(
            "Telegram ID отсутствует"
        )

    try:
        telegram_id = int(telegram_id)
    except (TypeError, ValueError) as exc:
        raise TelegramAuthError(
            "Некорректный Telegram ID"
        ) from exc

    return TelegramUserData(
        id=telegram_id,
        first_name=user_data.get("first_name"),
        last_name=user_data.get("last_name"),
        username=user_data.get("username"),
        language_code=user_data.get("language_code"),
        photo_url=user_data.get("photo_url"),
    )
