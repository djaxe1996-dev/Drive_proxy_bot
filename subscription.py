from datetime import datetime, timezone


def can_extend_subscription(expire) -> tuple[bool, str]:
    if not expire:
        return False, "Подписка отсутствует."

    if isinstance(expire, str):
        try:
            expire = datetime.fromisoformat(
                expire.replace("Z", "+00:00")
            )
        except ValueError:
            return False, "Некорректная дата окончания подписки."

    if expire.tzinfo is None:
        expire = expire.replace(tzinfo=timezone.utc)

    now = datetime.now(timezone.utc)
    delta = expire - now

    if delta.days > 3:
        days = delta.days
        hours = delta.seconds // 3600
        minutes = (delta.seconds % 3600) // 60

        return (
            False,
            "Продление станет доступно позже.\n\n"
            f"До окончания осталось:\n"
            f"{days} д. {hours} ч. {minutes} мин.",
        )

    return True, ""
