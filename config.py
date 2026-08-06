import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


def _get_required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Environment variable {name} is required")
    return value


def _get_bool_env(name: str, default: bool = True) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _get_int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise RuntimeError(f"Environment variable {name} must be an integer") from exc


def _get_optional_env(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip()


def _get_csv_env(name: str) -> list[str]:
    value = os.getenv(name, "")
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    bot_token: str
    database_url: str
    remnawave_base_url: str
    remnawave_api_token: str
    remnawave_api_token_header: str
    remnawave_api_key: str
    remnawave_users_create_path: str
    remnawave_users_update_path: str
    remnawave_subscription_base_url: str
    remnawave_subscription_path: str
    remnawave_verify_tls: bool
    remnawave_external_squad_uuid: str | None
    remnawave_internal_squad_uuids: list[str]
    access_days: int
    support_contact: str
    webhook_base_url: str
    webhook_secret: str
    webhook_path: str = "/telegram/webhook"
    

    web_server_host: str = "0.0.0.0"
    web_server_port: int = 8080


def load_settings() -> Settings:
    remnawave_base_url = _get_required_env("REMNAWAVE_BASE_URL").rstrip("/")
    subscription_base_url = _get_optional_env(
        "REMNAWAVE_SUBSCRIPTION_BASE_URL",
        remnawave_base_url,
    ).rstrip("/")
    subscription_path = _get_optional_env(
        "REMNAWAVE_SUBSCRIPTION_PATH",
        "/api/sub",
    ) or "/api/sub"
    users_create_path = _get_optional_env(
        "REMNAWAVE_USERS_CREATE_PATH",
        "/api/users",
    ) or "/api/users"
    users_update_path = _get_optional_env(
        "REMNAWAVE_USERS_UPDATE_PATH",
        users_create_path,
    ) or users_create_path
    external_squad_uuid = _get_optional_env("REMNAWAVE_EXTERNAL_SQUAD_UUID") or None

    return Settings(
        bot_token=_get_required_env("BOT_TOKEN"),
        database_url=_get_required_env("DATABASE_URL"),
        remnawave_base_url=remnawave_base_url,
        remnawave_api_token=_get_required_env("REMNAWAVE_API_TOKEN"),
        remnawave_api_token_header=_get_optional_env(
            "REMNAWAVE_API_TOKEN_HEADER",
            "Authorization",
        ) or "Authorization",
        remnawave_api_key=_get_optional_env("REMNAWAVE_API_KEY"),
        remnawave_users_create_path="/" + users_create_path.strip("/"),
        remnawave_users_update_path="/" + users_update_path.strip("/"),
        remnawave_subscription_base_url=subscription_base_url,
        remnawave_subscription_path="/" + subscription_path.strip("/"),
        remnawave_verify_tls=_get_bool_env("REMNAWAVE_VERIFY_TLS", default=True),
        remnawave_external_squad_uuid=external_squad_uuid,
        remnawave_internal_squad_uuids=_get_csv_env("REMNAWAVE_INTERNAL_SQUAD_UUIDS"),
        access_days=_get_int_env("ACCESS_DAYS", default=30),
        support_contact=os.getenv("SUPPORT_CONTACT", "@djaxe96").strip() or "@djaxe96",
        # Webhook
        webhook_base_url=_get_required_env("WEBHOOK_BASE_URL").rstrip("/"),
        webhook_secret=_get_required_env("WEBHOOK_SECRET"),

        # Можно оставить значения по умолчанию, но лучше читать из .env
        webhook_path=os.getenv("WEBHOOK_PATH", "/telegram/webhook").strip() or "/telegram/webhook",
        web_server_host=os.getenv("WEB_SERVER_HOST", "0.0.0.0").strip() or "0.0.0.0",
        web_server_port=int(os.getenv("WEB_SERVER_PORT", "8080")),
)



settings = load_settings()
