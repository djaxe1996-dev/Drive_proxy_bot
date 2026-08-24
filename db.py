from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import psycopg
from psycopg.rows import dict_row

from config import settings


logger = logging.getLogger(__name__)


def get_connection():
    return psycopg.connect(
        settings.database_url,
        row_factory=dict_row,
    )


def _coerce_expire_at(
    value: datetime | str | None,
    *,
    days: int,
) -> datetime:
    if value is None:
        return datetime.now(timezone.utc) + timedelta(days=days)

    if isinstance(value, str):
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    else:
        parsed = value

    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)

    return parsed.astimezone(timezone.utc)


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

def init_db() -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            # USERS
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id BIGSERIAL PRIMARY KEY,
                    telegram_id BIGINT UNIQUE,
                    reg_date TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    status TEXT NOT NULL DEFAULT 'inactive',
                    expire TIMESTAMPTZ,
                    client_id TEXT,
                    link TEXT,
                    email TEXT UNIQUE,
                    last_subscription_notice TEXT,
                    last_traffic_reset_month TEXT,
                    password_hash TEXT,
                    email_verified BOOLEAN NOT NULL DEFAULT FALSE,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )

            cur.execute(
                """
                ALTER TABLE users
                ADD COLUMN IF NOT EXISTS last_subscription_notice TEXT
                """
            )

            cur.execute(
                """
                ALTER TABLE users
                ADD COLUMN IF NOT EXISTS last_traffic_reset_month TEXT
                """
            )

            # EMAIL VERIFICATION CODES
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS email_verification_codes (
                    id BIGSERIAL PRIMARY KEY,

                    account_id BIGINT NOT NULL
                        REFERENCES users(id)
                        ON DELETE CASCADE,

                    code_hash TEXT NOT NULL,
                    expires_at TIMESTAMPTZ NOT NULL,
                    attempts SMALLINT NOT NULL DEFAULT 0,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    used_at TIMESTAMPTZ
                )
                """
            )

            cur.execute(
                """
                CREATE INDEX IF NOT EXISTS
                    idx_email_verification_account_id
                ON email_verification_codes(account_id)
                """
            )

            # REFRESH SESSIONS
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS refresh_sessions (
                    id BIGSERIAL PRIMARY KEY,

                    account_id BIGINT NOT NULL
                        REFERENCES users(id)
                        ON DELETE CASCADE,

                    jti TEXT NOT NULL UNIQUE,
                    expires_at TIMESTAMPTZ NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    revoked_at TIMESTAMPTZ
                )
                """
            )

            cur.execute(
                """
                CREATE INDEX IF NOT EXISTS
                    idx_refresh_sessions_account_id
                ON refresh_sessions(account_id)
                """
            )

            cur.execute(
                """
                CREATE INDEX IF NOT EXISTS
                    idx_refresh_sessions_active
                ON refresh_sessions(account_id)
                WHERE revoked_at IS NULL
                """
            )

        conn.commit()


# =========================================================
# TELEGRAM USERS
# =========================================================

def add_user(user_id: int) -> None:
    """
    Старое имя функции оставлено для совместимости.

    user_id фактически является telegram_id.
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (telegram_id)
                VALUES (%s)
                ON CONFLICT (telegram_id) DO NOTHING
                """,
                (user_id,),
            )

        conn.commit()


def get_user(
    user_id: int,
) -> dict[str, Any] | None:
    """
    Старое имя оставлено для handlers.py.

    user_id фактически является telegram_id.
    """

    return get_user_by_telegram_id(user_id)


def get_user_by_telegram_id(
    telegram_id: int,
) -> dict[str, Any] | None:
    """
    Получить пользователя по Telegram ID.

    Используется ботом и Mini App API.
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT *
                FROM users
                WHERE telegram_id = %s
                LIMIT 1
                """,
                (telegram_id,),
            )

            return cur.fetchone()


def get_user_by_id(
    account_id: int,
) -> dict[str, Any] | None:
    """
    Получить пользователя по внутреннему ID DriveProxy.
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT *
                FROM users
                WHERE id = %s
                LIMIT 1
                """,
                (account_id,),
            )

            return cur.fetchone()


def get_user_by_email(
    email: str,
) -> dict[str, Any] | None:
    clean_email = email.lower().strip()

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT *
                FROM users
                WHERE LOWER(email) = %s
                LIMIT 1
                """,
                (clean_email,),
            )

            return cur.fetchone()


def create_telegram_user(
    telegram_id: int,
) -> dict[str, Any]:
    """
    Создаёт Telegram-пользователя, если его ещё нет.

    Если пользователь уже существует,
    возвращает существующую запись.
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (
                    telegram_id
                )
                VALUES (%s)

                ON CONFLICT (telegram_id)
                DO UPDATE SET
                    updated_at = NOW()

                RETURNING *
                """,
                (telegram_id,),
            )

            user = cur.fetchone()

        conn.commit()

    if user is None:
        raise RuntimeError(
            "Не удалось создать Telegram пользователя"
        )

    return user


def get_or_create_telegram_user(
    telegram_id: int,
) -> dict[str, Any]:
    """
    Возвращает существующего Telegram-пользователя
    либо создаёт нового.
    """

    user = get_user_by_telegram_id(
        telegram_id
    )

    if user:
        return user

    return create_telegram_user(
        telegram_id
    )


def link_telegram_to_account(
    account_id: int,
    telegram_id: int,
) -> None:
    """
    Привязывает Telegram ID к существующему аккаунту.

    Не позволяет привязать один Telegram ID
    к двум разным аккаунтам.
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id
                FROM users
                WHERE telegram_id = %s
                FOR UPDATE
                """,
                (telegram_id,),
            )

            existing = cur.fetchone()

            if (
                existing
                and existing["id"] != account_id
            ):
                raise ValueError(
                    "Этот Telegram уже привязан "
                    "к другому аккаунту"
                )

            cur.execute(
                """
                SELECT id
                FROM users
                WHERE id = %s
                FOR UPDATE
                """,
                (account_id,),
            )

            account = cur.fetchone()

            if not account:
                raise ValueError(
                    "Аккаунт не найден"
                )

            cur.execute(
                """
                UPDATE users
                SET
                    telegram_id = %s,
                    updated_at = NOW()
                WHERE id = %s
                """,
                (
                    telegram_id,
                    account_id,
                ),
            )

        conn.commit()


def set_email(
    user_id: int,
    email: str,
) -> tuple[bool, str]:
    clean_email = email.lower().strip()

    with get_connection() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT telegram_id
                    FROM users
                    WHERE LOWER(email) = %s
                    """,
                    (clean_email,),
                )

                existing = cur.fetchone()

                if (
                    existing
                    and existing["telegram_id"] != user_id
                ):
                    return (
                        False,
                        "Этот email уже используется другим пользователем",
                    )

                cur.execute(
                    """
                    UPDATE users
                    SET
                        email = %s,
                        updated_at = NOW()
                    WHERE telegram_id = %s
                    """,
                    (
                        clean_email,
                        user_id,
                    ),
                )

            conn.commit()

        except psycopg.IntegrityError:
            conn.rollback()

            return (
                False,
                "Этот email уже используется другим пользователем",
            )

    return True, "Email сохранен"


# =========================================================
# SUBSCRIPTIONS
# =========================================================

def activate_user(
    user_id: int,
    days: int = 30,
    client_id: str | None = None,
    link: str | None = None,
    expire_at: datetime | str | None = None,
) -> None:
    expire_date = _coerce_expire_at(
        expire_at,
        days=days,
    )

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET
                    status = 'active',
                    expire = %s,
                    client_id = %s,
                    link = %s,
                    last_subscription_notice = NULL,
                    updated_at = NOW()
                WHERE telegram_id = %s
                """,
                (
                    expire_date,
                    client_id,
                    link,
                    user_id,
                ),
            )

        conn.commit()


def extend_subscription(
    user_id: int,
    days: int,
    client_id: str | None = None,
    link: str | None = None,
    expire_at: datetime | str | None = None,
) -> None:
    new_expire = _coerce_expire_at(
        expire_at,
        days=days,
    )

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET
                    status = 'active',
                    expire = %s,
                    client_id = COALESCE(%s, client_id),
                    link = COALESCE(%s, link),
                    last_subscription_notice = NULL,
                    updated_at = NOW()
                WHERE telegram_id = %s
                """,
                (
                    new_expire,
                    client_id,
                    link,
                    user_id,
                ),
            )

        conn.commit()


def deactivate_user(
    user_id: int,
) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET
                    status = 'inactive',
                    expire = NULL,
                    updated_at = NOW()
                WHERE telegram_id = %s
                """,
                (user_id,),
            )

        conn.commit()


def check_subscription(
    user: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not user or not user.get("expire"):
        return user

    now = datetime.now(timezone.utc)
    expire_date = user["expire"]

    try:
        if expire_date < now:
            telegram_id = user.get("telegram_id")

            if telegram_id is not None:
                deactivate_user(
                    telegram_id
                )

            user["status"] = "inactive"
            user["expire"] = None

    except Exception as exc:
        logger.exception(
            f"Ошибка проверки даты: {exc}"
        )

    return user


def can_get_subscription(
    user: dict[str, Any] | None,
) -> tuple[bool, str]:
    if not user:
        return (
            False,
            "Пользователь не найден. Нажмите /start",
        )

    if not user.get("email"):
        return (
            False,
            "Перед получением подписки сначала укажите email",
        )

    return True, "OK"


def get_users_for_subscription_notices(
    limit: int = 100,
) -> list[dict[str, Any]]:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    telegram_id,
                    expire,
                    link
                FROM users
                WHERE telegram_id IS NOT NULL
                  AND expire IS NOT NULL
                  AND expire <= NOW() + INTERVAL '3 days'
                  AND (
                    last_subscription_notice IS NULL
                    OR last_subscription_notice = ''
                    OR last_subscription_notice <= (CURRENT_DATE - 3)::TEXT
                  )
                ORDER BY expire ASC
                LIMIT %s
                """,
                (limit,),
            )

            return list(cur.fetchall())


def mark_subscription_notice_sent(
    telegram_id: int,
) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET
                    last_subscription_notice = CURRENT_DATE::TEXT,
                    updated_at = NOW()
                WHERE telegram_id = %s
                """,
                (telegram_id,),
            )

        conn.commit()


def get_users_for_monthly_traffic_reset(
    reset_month: str,
    limit: int = 100,
) -> list[dict[str, Any]]:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    telegram_id,
                    client_id
                FROM users
                WHERE client_id IS NOT NULL
                  AND client_id <> ''
                  AND status = 'active'
                  AND expire IS NOT NULL
                  AND expire > NOW()
                  AND (
                    last_traffic_reset_month IS NULL
                    OR last_traffic_reset_month <> %s
                  )
                ORDER BY telegram_id ASC
                LIMIT %s
                """,
                (
                    reset_month,
                    limit,
                ),
            )

            return list(cur.fetchall())


def mark_monthly_traffic_reset_done(
    telegram_id: int,
    reset_month: str,
) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET
                    last_traffic_reset_month = %s,
                    updated_at = NOW()
                WHERE telegram_id = %s
                """,
                (
                    reset_month,
                    telegram_id,
                ),
            )

        conn.commit()


# =========================================================
# EMAIL REGISTRATION
# =========================================================

def create_email_user(
    email: str,
    password_hash: str,
) -> dict[str, Any]:
    clean_email = email.lower().strip()

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (
                    email,
                    password_hash,
                    email_verified
                )
                VALUES (%s, %s, FALSE)
                RETURNING *
                """,
                (
                    clean_email,
                    password_hash,
                ),
            )

            user = cur.fetchone()

        conn.commit()

    if user is None:
        raise RuntimeError(
            "Не удалось создать пользователя"
        )

    return user


def update_email_user_password(
    account_id: int,
    password_hash: str,
) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET
                    password_hash = %s,
                    updated_at = NOW()
                WHERE id = %s
                """,
                (
                    password_hash,
                    account_id,
                ),
            )

        conn.commit()


# =========================================================
# EMAIL VERIFICATION
# =========================================================

def create_verification_code(
    account_id: int,
    code_hash: str,
    expires_at: datetime,
) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE email_verification_codes
                SET used_at = NOW()
                WHERE account_id = %s
                  AND used_at IS NULL
                """,
                (account_id,),
            )

            cur.execute(
                """
                INSERT INTO email_verification_codes (
                    account_id,
                    code_hash,
                    expires_at
                )
                VALUES (%s, %s, %s)
                """,
                (
                    account_id,
                    code_hash,
                    expires_at,
                ),
            )

        conn.commit()


def get_active_verification_code(
    account_id: int,
) -> dict[str, Any] | None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT *
                FROM email_verification_codes
                WHERE account_id = %s
                  AND used_at IS NULL
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (account_id,),
            )

            return cur.fetchone()


def increment_verification_attempts(
    verification_id: int,
) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE email_verification_codes
                SET attempts = attempts + 1
                WHERE id = %s
                """,
                (verification_id,),
            )

        conn.commit()


def verify_user_email(
    account_id: int,
    verification_id: int,
) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET
                    email_verified = TRUE,
                    updated_at = NOW()
                WHERE id = %s
                """,
                (account_id,),
            )

            cur.execute(
                """
                UPDATE email_verification_codes
                SET used_at = NOW()
                WHERE id = %s
                """,
                (verification_id,),
            )

        conn.commit()


# =========================================================
# REFRESH SESSIONS
# =========================================================

def create_refresh_session(
    account_id: int,
    jti: str,
    expires_at: datetime,
) -> dict[str, Any]:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO refresh_sessions (
                    account_id,
                    jti,
                    expires_at
                )
                VALUES (%s, %s, %s)
                RETURNING *
                """,
                (
                    account_id,
                    jti,
                    expires_at,
                ),
            )

            session = cur.fetchone()

        conn.commit()

    if session is None:
        raise RuntimeError(
            "Не удалось создать refresh-сессию"
        )

    return session


def get_refresh_session(
    jti: str,
) -> dict[str, Any] | None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT *
                FROM refresh_sessions
                WHERE jti = %s
                LIMIT 1
                """,
                (jti,),
            )

            return cur.fetchone()


def get_active_refresh_session(
    jti: str,
) -> dict[str, Any] | None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT *
                FROM refresh_sessions
                WHERE jti = %s
                  AND revoked_at IS NULL
                  AND expires_at > NOW()
                LIMIT 1
                """,
                (jti,),
            )

            return cur.fetchone()


def revoke_refresh_session(
    jti: str,
) -> bool:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE refresh_sessions
                SET revoked_at = NOW()
                WHERE jti = %s
                  AND revoked_at IS NULL
                """,
                (jti,),
            )

            changed = cur.rowcount > 0

        conn.commit()

    return changed


def revoke_all_refresh_sessions(
    account_id: int,
) -> int:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE refresh_sessions
                SET revoked_at = NOW()
                WHERE account_id = %s
                  AND revoked_at IS NULL
                """,
                (account_id,),
            )

            changed = cur.rowcount

        conn.commit()

    return changed


def cleanup_refresh_sessions() -> int:
    """
    Удаляет старые истёкшие или отозванные
    refresh-сессии.
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                DELETE FROM refresh_sessions
                WHERE
                    expires_at < NOW() - INTERVAL '7 days'
                    OR (
                        revoked_at IS NOT NULL
                        AND revoked_at < NOW() - INTERVAL '7 days'
                    )
                """
            )

            deleted = cur.rowcount

        conn.commit()

    return deleted

def set_client_id(
    telegram_id: int,
    client_id: str,
) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET
                    client_id = %s,
                    updated_at = NOW()
                WHERE telegram_id = %s
                """,
                (
                    client_id,
                    telegram_id,
                ),
            )

        conn.commit()
