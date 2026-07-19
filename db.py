from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import psycopg
from psycopg.rows import dict_row

from config import settings


def get_connection():
    return psycopg.connect(settings.database_url, row_factory=dict_row)


def _coerce_expire_at(value: datetime | str | None, *, days: int) -> datetime:
    if value is None:
        return datetime.now(timezone.utc) + timedelta(days=days)

    if isinstance(value, str):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    else:
        parsed = value

    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def init_db():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id BIGINT PRIMARY KEY,
                    reg_date TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    status TEXT NOT NULL DEFAULT 'inactive',
                    expire TIMESTAMPTZ,
                    client_id TEXT,
                    link TEXT,
                    email TEXT UNIQUE
                )
                """
            )
        conn.commit()


def add_user(user_id: int):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (user_id)
                VALUES (%s)
                ON CONFLICT (user_id) DO NOTHING
                """,
                (user_id,),
            )
        conn.commit()


def get_user(user_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM users WHERE user_id = %s",
                (user_id,),
            )
            return cur.fetchone()


def get_user_by_email(email: str) -> dict[str, Any] | None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM users WHERE email = %s",
                (email.lower().strip(),),
            )
            return cur.fetchone()


def set_email(user_id: int, email: str) -> tuple[bool, str]:
    clean_email = email.lower().strip()

    with get_connection() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT user_id FROM users WHERE email = %s",
                    (clean_email,),
                )
                existing = cur.fetchone()

                if existing and existing["user_id"] != user_id:
                    return False, "Этот email уже используется другим пользователем"

                cur.execute(
                    """
                    UPDATE users
                    SET email = %s
                    WHERE user_id = %s
                    """,
                    (clean_email, user_id),
                )
            conn.commit()
        except psycopg.IntegrityError:
            conn.rollback()
            return False, "Этот email уже используется другим пользователем"

    return True, "Email сохранен"


def activate_user(
    user_id: int,
    days: int = 30,
    client_id: str | None = None,
    link: str | None = None,
    expire_at: datetime | str | None = None,
):
    expire_date = _coerce_expire_at(expire_at, days=days)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET status = 'active',
                    expire = %s,
                    client_id = %s,
                    link = %s
                WHERE user_id = %s
                """,
                (expire_date, client_id, link, user_id),
            )
        conn.commit()


def extend_subscription(
    user_id: int,
    days: int,
    client_id: str | None = None,
    link: str | None = None,
    expire_at: datetime | str | None = None,
):
    new_expire = _coerce_expire_at(expire_at, days=days)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET status = 'active',
                    expire = %s,
                    client_id = COALESCE(%s, client_id),
                    link = COALESCE(%s, link)
                WHERE user_id = %s
                """,
                (new_expire, client_id, link, user_id),
            )
        conn.commit()


def deactivate_user(user_id: int):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET status = 'inactive',
                    expire = NULL
                WHERE user_id = %s
                """,
                (user_id,),
            )
        conn.commit()


def check_subscription(user: dict[str, Any] | None) -> dict[str, Any] | None:
    if not user or not user.get("expire"):
        return user

    now = datetime.now(timezone.utc)
    expire_date = user["expire"]

    try:
        if expire_date < now:
            deactivate_user(user["user_id"])
            user["status"] = "inactive"
            user["expire"] = None
    except Exception as exc:
        print(f"Ошибка проверки даты: {exc}")

    return user


def can_get_subscription(user: dict[str, Any] | None) -> tuple[bool, str]:
    if not user:
        return False, "Пользователь не найден. Нажмите /start"

    if not user.get("email"):
        return False, "Перед получением подписки сначала укажите email"

    return True, "OK"
