import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


def _get_required_env(name: str) -> str:
    value = os.getenv(name, "").strip()

    if not value:
        raise RuntimeError(
            f"Environment variable {name} is required"
        )

    return value


def _get_bool_env(
    name: str,
    default: bool = True,
) -> bool:
    value = os.getenv(name)

    if value is None:
        return default

    return value.strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _get_int_env(
    name: str,
    default: int,
) -> int:
    value = os.getenv(name)

    if value is None or not value.strip():
        return default

    try:
        return int(value)

    except ValueError as exc:
        raise RuntimeError(
            f"Environment variable {name} must be an integer"
        ) from exc


def _get_optional_env(
    name: str,
    default: str = "",
) -> str:
    value = os.getenv(name)

    if value is None:
        return default

    return value.strip()


def _get_csv_env(name: str) -> list[str]:
    value = os.getenv(name, "")

    return [
        item.strip()
        for item in value.split(",")
        if item.strip()
    ]


@dataclass(frozen=True)
class Settings:
    # Telegram
    bot_token: str

    # Database
    database_url: str

    # Remnawave
    remnawave_base_url: str
    remnawave_api_token: str
    remnawave_api_token_header: str
    remnawave_api_key: str

    remnawave_users_create_path: str
    remnawave_users_update_path: str

    # НОВОЕ
    remnawave_users_get_path: str

    remnawave_subscription_base_url: str
    remnawave_subscription_path: str
    remnawave_verify_tls: bool
    remnawave_external_squad_uuid: str | None
    remnawave_internal_squad_uuids: list[str]

    # App
    access_days: int
    support_contact: str
    cors_origins: list[str]

    # Webhook
    webhook_base_url: str
    webhook_secret: str

    # SMTP
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    smtp_from_email: str
    smtp_from_name: str

    # JWT
    jwt_secret: str
    jwt_algorithm: str
    jwt_access_minutes: int
    jwt_refresh_days: int

    # Defaults
    webhook_path: str = "/telegram/webhook"
    web_server_host: str = "0.0.0.0"
    web_server_port: int = 8080


def load_settings() -> Settings:
    remnawave_base_url = _get_required_env(
        "REMNAWAVE_BASE_URL"
    ).rstrip("/")

    subscription_base_url = _get_optional_env(
        "REMNAWAVE_SUBSCRIPTION_BASE_URL",
        remnawave_base_url,
    ).rstrip("/")

    subscription_path = (
        _get_optional_env(
            "REMNAWAVE_SUBSCRIPTION_PATH",
            "/api/sub",
        )
        or "/api/sub"
    )

    users_create_path = (
        _get_optional_env(
            "REMNAWAVE_USERS_CREATE_PATH",
            "/api/users",
        )
        or "/api/users"
    )

    users_update_path = (
        _get_optional_env(
            "REMNAWAVE_USERS_UPDATE_PATH",
            users_create_path,
        )
        or users_create_path
    )

    # НОВОЕ
    users_get_path = (
        _get_optional_env(
            "REMNAWAVE_USERS_GET_PATH",
            "/api/users",
        )
        or "/api/users"
    )

    external_squad_uuid = (
        _get_optional_env(
            "REMNAWAVE_EXTERNAL_SQUAD_UUID"
        )
        or None
    )

    return Settings(
        # Telegram
        bot_token=_get_required_env(
            "BOT_TOKEN"
        ),

        # Database
        database_url=_get_required_env(
            "DATABASE_URL"
        ),

        # Remnawave
        remnawave_base_url=remnawave_base_url,

        remnawave_api_token=_get_required_env(
            "REMNAWAVE_API_TOKEN"
        ),

        remnawave_api_token_header=(
            _get_optional_env(
                "REMNAWAVE_API_TOKEN_HEADER",
                "Authorization",
            )
            or "Authorization"
        ),

        remnawave_api_key=_get_optional_env(
            "REMNAWAVE_API_KEY"
        ),

        remnawave_users_create_path=(
            "/"
            + users_create_path.strip("/")
        ),

        remnawave_users_update_path=(
            "/"
            + users_update_path.strip("/")
        ),

        # НОВОЕ
        remnawave_users_get_path=(
            "/"
            + users_get_path.strip("/")
        ),

        remnawave_subscription_base_url=(
            subscription_base_url
        ),

        remnawave_subscription_path=(
            "/"
            + subscription_path.strip("/")
        ),

        remnawave_verify_tls=_get_bool_env(
            "REMNAWAVE_VERIFY_TLS",
            default=True,
        ),

        remnawave_external_squad_uuid=(
            external_squad_uuid
        ),

        remnawave_internal_squad_uuids=(
            _get_csv_env(
                "REMNAWAVE_INTERNAL_SQUAD_UUIDS"
            )
        ),

        # App
        access_days=_get_int_env(
            "ACCESS_DAYS",
            default=30,
        ),

        support_contact=(
            os.getenv(
                "SUPPORT_CONTACT",
                "@djaxe96",
            ).strip()
            or "@djaxe96"
        ),

        cors_origins=(
            _get_csv_env(
                "CORS_ORIGINS"
            )
            or [
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                "https://apps.website-perevalov.ru",
            ]
        ),

        # Webhook
        webhook_base_url=(
            _get_required_env(
                "WEBHOOK_BASE_URL"
            ).rstrip("/")
        ),

        webhook_secret=_get_required_env(
            "WEBHOOK_SECRET"
        ),

        webhook_path=(
            os.getenv(
                "WEBHOOK_PATH",
                "/telegram/webhook",
            ).strip()
            or "/telegram/webhook"
        ),

        web_server_host=(
            os.getenv(
                "WEB_SERVER_HOST",
                "0.0.0.0",
            ).strip()
            or "0.0.0.0"
        ),

        web_server_port=_get_int_env(
            "WEB_SERVER_PORT",
            default=8080,
        ),

        # SMTP / Yandex Cloud Postbox
        smtp_host=_get_required_env(
            "SMTP_HOST"
        ),

        smtp_port=_get_int_env(
            "SMTP_PORT",
            default=587,
        ),

        smtp_username=_get_required_env(
            "SMTP_USERNAME"
        ),

        smtp_password=_get_required_env(
            "SMTP_PASSWORD"
        ),

        smtp_from_email=_get_required_env(
            "SMTP_FROM_EMAIL"
        ),

        smtp_from_name=(
            _get_optional_env(
                "SMTP_FROM_NAME",
                "DriveProxy",
            )
            or "DriveProxy"
        ),

        # JWT
        jwt_secret=_get_required_env(
            "JWT_SECRET"
        ),

        jwt_algorithm=(
            _get_optional_env(
                "JWT_ALGORITHM",
                "HS256",
            )
            or "HS256"
        ),

        jwt_access_minutes=_get_int_env(
            "JWT_ACCESS_MINUTES",
            default=15,
        ),

        jwt_refresh_days=_get_int_env(
            "JWT_REFRESH_DAYS",
            default=30,
        ),
    )


settings = load_settings()
