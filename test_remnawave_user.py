from pprint import pprint

from db import get_connection
from remnawave import api, RemnawaveError


def main():
    # Получаем пользователей Telegram из PostgreSQL
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    id,
                    telegram_id,
                    email,
                    status,
                    expire,
                    client_id,
                    link
                FROM users
                WHERE telegram_id IS NOT NULL
                ORDER BY id DESC
                """
            )

            users = cur.fetchall()

    if not users:
        raise RuntimeError(
            "В PostgreSQL нет пользователей с telegram_id"
        )

    print()
    print("=" * 60)
    print("ПОЛЬЗОВАТЕЛИ POSTGRESQL")
    print("=" * 60)

    for user in users:
        pprint(user)
        print("-" * 60)

    print()
    print("=" * 60)
    print("ПОИСК ПОЛЬЗОВАТЕЛЯ В REMNAWAVE")
    print("=" * 60)

    found = False

    for user in users:
        telegram_id = user["telegram_id"]

        username = f"tg_{telegram_id}"

        print()
        print(f"Ищем: {username}")

        try:
            remnawave_user = api.get_user_by_username(
                username
            )

        except RemnawaveError as exc:
            print(
                f"Не найден / ошибка: {exc}"
            )
            continue

        print()
        print("НАЙДЕН ПОЛЬЗОВАТЕЛЬ REMNAWAVE:")
        pprint(remnawave_user)

        found = True

        break

    if not found:
        print()
        print("=" * 60)
        print(
            "Ни один пользователь PostgreSQL "
            "не найден в Remnawave"
        )
        print("=" * 60)


if __name__ == "__main__":
    main()