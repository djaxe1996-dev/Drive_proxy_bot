from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from aiogram.utils.web_app import safe_parse_webapp_init_data
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from config import settings

from db import (
    get_or_create_telegram_user,
    set_client_id,
)

from remnawave import (
    RemnawaveError,
    api,
    bytes_to_gb,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/miniapp",
    tags=["miniapp"],
)


# =========================================================
# REQUEST MODELS
# =========================================================


class MiniAppProfileRequest(BaseModel):
    init_data: str


class MiniAppDevicesRequest(BaseModel):
    init_data: str


class MiniAppDeleteDeviceRequest(BaseModel):
    init_data: str
    hwid: str

class MiniAppRenewRequest(BaseModel):
    init_data: str


# =========================================================
# TELEGRAM AUTH
# =========================================================


def validate_init_data(
    init_data: str,
):
    if not init_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Telegram initData отсутствует",
        )

    try:
        parsed = safe_parse_webapp_init_data(
            token=settings.bot_token,
            init_data=init_data,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Некорректные данные Telegram",
        ) from exc

    if not parsed.user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Telegram пользователь не найден",
        )

    return parsed


# =========================================================
# HELPERS
# =========================================================


def normalize_datetime(
    value,
) -> datetime | None:
    if value is None:
        return None

    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(
                tzinfo=timezone.utc,
            )

        return value.astimezone(
            timezone.utc
        )

    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(
                value.replace(
                    "Z",
                    "+00:00",
                )
            )

            if parsed.tzinfo is None:
                parsed = parsed.replace(
                    tzinfo=timezone.utc,
                )

            return parsed.astimezone(
                timezone.utc
            )

        except ValueError:
            return None

    return None


def build_remnawave_data(
    raw_user: dict,
) -> dict:
    traffic_used_bytes = (
        raw_user.get("usedTrafficBytes")
        or raw_user.get("trafficUsedBytes")
        or raw_user.get("usedTraffic")
        or raw_user.get("userTraffic")
        or 0
    )

    traffic_limit_bytes = (
        raw_user.get("trafficLimitBytes")
        or 0
    )

    device_count = (
        raw_user.get("hwidDevicesConnectedCount")
        or raw_user.get("hwidDeviceCount")
        or raw_user.get("deviceCount")
        or 0
    )

    device_limit = (
        raw_user.get("hwidDeviceLimit")
        or raw_user.get("deviceLimit")
        or 1
    )

    return {
        "id": raw_user.get("id"),

        "uuid": raw_user.get("uuid"),

        "username": raw_user.get(
            "username"
        ),

        "status": raw_user.get(
            "status"
        ),

        "expire_at": raw_user.get(
            "expireAt"
        ),

        "subscription_url": raw_user.get(
            "subscriptionUrl"
        ),

        "traffic_used_bytes": int(
            traffic_used_bytes or 0
        ),

        "traffic_limit_bytes": int(
            traffic_limit_bytes or 0
        ),

        "device_count": int(
            device_count or 0
        ),

        "device_limit": int(
            device_limit or 1
        ),

        "raw_user": raw_user,
    }


async def load_remnawave_user(
    *,
    telegram_id: int,
    user: dict,
) -> tuple[
    dict | None,
    str | None,
]:
    client_id = user.get(
        "client_id"
    )

    if client_id:
        remnawave_user = (
            await asyncio.to_thread(
                api.get_user_stats,
                client_id,
            )
        )

        return (
            remnawave_user,
            str(client_id),
        )

    remnawave_username = (
        f"tg_{telegram_id}"
    )

    raw_user = (
        await asyncio.to_thread(
            api.get_user_by_username,
            remnawave_username,
        )
    )

    remnawave_user = (
        build_remnawave_data(
            raw_user
        )
    )

    resolved_client_id = (
        raw_user.get("uuid")
        or raw_user.get("id")
    )

    if resolved_client_id:
        resolved_client_id = str(
            resolved_client_id
        )

        await asyncio.to_thread(
            set_client_id,
            telegram_id,
            resolved_client_id,
        )

    return (
        remnawave_user,
        resolved_client_id,
    )


def normalize_device(
    device: dict,
) -> dict:
    return {
        "id": (
            device.get("id")
            or device.get("uuid")
        ),

        "hwid": (
            device.get("hwid")
            or device.get("deviceHwid")
            or ""
        ),

        "platform": (
            device.get("platform")
            or device.get("devicePlatform")
            or ""
        ),

        "device_model": (
            device.get("deviceModel")
            or device.get("model")
            or ""
        ),

        "os_version": (
            device.get("osVersion")
            or ""
        ),

        "user_agent": (
            device.get("userAgent")
            or ""
        ),

        "request_ip": (
            device.get("requestIp")
            or device.get("ip")
        ),

        "created_at": (
            device.get("createdAt")
        ),

        "updated_at": (
            device.get("updatedAt")
        ),
    }


# =========================================================
# PROFILE
# =========================================================


@router.post("/profile")
async def miniapp_profile(
    payload: MiniAppProfileRequest,
):
    telegram_data = validate_init_data(
        payload.init_data
    )

    telegram_user = (
        telegram_data.user
    )

    user = await asyncio.to_thread(
        get_or_create_telegram_user,
        telegram_user.id,
    )

    db_expire = normalize_datetime(
        user.get("expire")
    )

    remnawave_user = None

    client_id = user.get(
        "client_id"
    )

    try:
        (
            remnawave_user,
            client_id,
        ) = await load_remnawave_user(
            telegram_id=telegram_user.id,
            user=user,
        )

    except RemnawaveError as exc:
        logger.warning(
            "Не удалось получить пользователя "
            "Remnawave telegram_id=%s: %s",
            telegram_user.id,
            exc,
        )

    except Exception:
        logger.exception(
            "Ошибка получения данных "
            "Remnawave telegram_id=%s",
            telegram_user.id,
        )

    traffic_used_gb = 0.0
    traffic_limit_gb = 0.0

    device_count = 0
    device_limit = 1

    final_status = (
        user.get("status")
        or "inactive"
    )

    final_expire = (
        db_expire
    )

    final_subscription_url = (
        user.get("link")
    )

    if remnawave_user:
        traffic_used_gb = (
            bytes_to_gb(
                remnawave_user.get(
                    "traffic_used_bytes"
                )
            )
        )

        traffic_limit_gb = (
            bytes_to_gb(
                remnawave_user.get(
                    "traffic_limit_bytes"
                )
            )
        )

        device_count = int(
            remnawave_user.get(
                "device_count",
                0,
            )
            or 0
        )

        device_limit = int(
            remnawave_user.get(
                "device_limit",
                1,
            )
            or 1
        )

        remnawave_status = str(
            remnawave_user.get(
                "status"
            )
            or ""
        ).upper()

        if remnawave_status:
            final_status = (
                "active"
                if remnawave_status == "ACTIVE"
                else "inactive"
            )

        remnawave_expire = (
            normalize_datetime(
                remnawave_user.get(
                    "expire_at"
                )
            )
        )

        if remnawave_expire:
            final_expire = (
                remnawave_expire
            )

        remnawave_link = (
            remnawave_user.get(
                "subscription_url"
            )
        )

        if remnawave_link:
            final_subscription_url = (
                remnawave_link
            )

    now = datetime.now(
        timezone.utc
    )

    if (
        final_expire is None
        or final_expire <= now
    ):
        final_status = "inactive"

    return {
        "id":
            user.get("id"),

        "telegram_id":
            user.get("telegram_id"),

        "first_name":
            telegram_user.first_name,

        "last_name":
            telegram_user.last_name,

        "username":
            telegram_user.username,

        "email":
            user.get("email"),

        "reg_date":
            user.get("reg_date"),

        "status":
            final_status,

        "expire":
            final_expire,

        "subscription_url":
            final_subscription_url,

        "plan":
            "Free",

        "traffic_used_gb":
            traffic_used_gb,

        "traffic_limit_gb":
            traffic_limit_gb,

        "traffic_unlimited":
            traffic_limit_gb <= 0,

        "device_count":
            device_count,

        "device_limit":
            device_limit,

        "client_id":
            client_id,

        "remnawave_connected":
            remnawave_user is not None,
    }


# =========================================================
# DEVICES
# =========================================================


@router.post("/devices")
async def miniapp_devices(
    payload: MiniAppDevicesRequest,
):
    telegram_data = validate_init_data(
        payload.init_data
    )

    telegram_user = (
        telegram_data.user
    )

    user = await asyncio.to_thread(
        get_or_create_telegram_user,
        telegram_user.id,
    )

    try:
        (
            remnawave_user,
            client_id,
        ) = await load_remnawave_user(
            telegram_id=telegram_user.id,
            user=user,
        )

    except RemnawaveError as exc:
        logger.warning(
            "Не удалось получить пользователя "
            "Remnawave для устройств "
            "telegram_id=%s: %s",
            telegram_user.id,
            exc,
        )

        return {
            "device_count": 0,
            "device_limit": 1,
            "devices": [],
            "client_id": user.get(
                "client_id"
            ),
            "remnawave_connected": False,
        }

    except Exception:
        logger.exception(
            "Ошибка получения пользователя "
            "Remnawave для устройств "
            "telegram_id=%s",
            telegram_user.id,
        )

        return {
            "device_count": 0,
            "device_limit": 1,
            "devices": [],
            "client_id": user.get(
                "client_id"
            ),
            "remnawave_connected": False,
        }

    if not remnawave_user:
        return {
            "device_count": 0,
            "device_limit": 1,
            "devices": [],
            "client_id": client_id,
            "remnawave_connected": False,
        }

    remnawave_user_id = (
        remnawave_user.get("id")
    )

    device_limit = int(
        remnawave_user.get(
            "device_limit",
            1,
        )
        or 1
    )

    if not remnawave_user_id:
        logger.warning(
            "Remnawave internal user id "
            "отсутствует telegram_id=%s",
            telegram_user.id,
        )

        return {
            "device_count": 0,
            "device_limit": device_limit,
            "devices": [],
            "client_id": client_id,
            "remnawave_connected": True,
        }

    try:
        raw_devices = (
            await asyncio.to_thread(
                api.get_user_devices,
                remnawave_user_id,
            )
        )

    except RemnawaveError as exc:
        logger.warning(
            "Не удалось получить "
            "HWID устройства "
            "telegram_id=%s: %s",
            telegram_user.id,
            exc,
        )

        return {
            "device_count": 0,
            "device_limit": device_limit,
            "devices": [],
            "client_id": client_id,
            "remnawave_connected": True,
        }

    except Exception:
        logger.exception(
            "Ошибка получения "
            "HWID устройств "
            "telegram_id=%s",
            telegram_user.id,
        )

        return {
            "device_count": 0,
            "device_limit": device_limit,
            "devices": [],
            "client_id": client_id,
            "remnawave_connected": True,
        }

    devices = []

    for device in raw_devices:
        if not isinstance(
            device,
            dict,
        ):
            continue

        devices.append(
            normalize_device(
                device
            )
        )

    return {
        "device_count":
            len(devices),

        "device_limit":
            device_limit,

        "devices":
            devices,

        "client_id":
            client_id,

        "remnawave_connected":
            True,
    }


# =========================================================
# DELETE DEVICE
# =========================================================


@router.post("/devices/delete")
async def miniapp_delete_device(
    payload: MiniAppDeleteDeviceRequest,
):
    telegram_data = validate_init_data(
        payload.init_data
    )

    telegram_user = (
        telegram_data.user
    )

    hwid = payload.hwid.strip()

    if not hwid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="HWID устройства не указан",
        )

    user = await asyncio.to_thread(
        get_or_create_telegram_user,
        telegram_user.id,
    )

    try:
        (
            remnawave_user,
            client_id,
        ) = await load_remnawave_user(
            telegram_id=telegram_user.id,
            user=user,
        )

    except RemnawaveError as exc:
        logger.warning(
            "Не удалось получить пользователя "
            "Remnawave для удаления устройства "
            "telegram_id=%s: %s",
            telegram_user.id,
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "Не удалось получить пользователя "
                "из Remnawave"
            ),
        ) from exc

    except Exception as exc:
        logger.exception(
            "Ошибка получения пользователя "
            "Remnawave для удаления устройства "
            "telegram_id=%s",
            telegram_user.id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Внутренняя ошибка сервера",
        ) from exc

    if not remnawave_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь Remnawave не найден",
        )

    remnawave_user_id = (
        remnawave_user.get("id")
    )

    if not remnawave_user_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "У пользователя отсутствует "
                "Remnawave ID"
            ),
        )

    try:
        await asyncio.to_thread(
            api.delete_user_device,
            user_id=remnawave_user_id,
            hwid=hwid,
        )

    except RemnawaveError as exc:
        logger.warning(
            "Не удалось удалить устройство "
            "telegram_id=%s hwid=%s: %s",
            telegram_user.id,
            hwid,
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Не удалось удалить устройство",
        ) from exc

    return {
        "success": True,
        "hwid": hwid,
        "client_id": client_id,
    }

@router.post("/renew")
async def miniapp_renew_subscription(
    payload: MiniAppRenewRequest,
):
    telegram_data = validate_init_data(
        payload.init_data
    )

    telegram_user = telegram_data.user

    user = await asyncio.to_thread(
        get_or_create_telegram_user,
        telegram_user.id,
    )

    expire = normalize_datetime(
        user.get("expire")
    )

    now = datetime.now(
        timezone.utc
    )

    if (
        expire is not None
        and expire > now
    ):
        remaining_seconds = (
            expire - now
        ).total_seconds()

        remaining_days = (
            remaining_seconds
            / 86400
        )

        if remaining_days > 3:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Продление доступно, когда "
                    "до окончания подписки "
                    "остаётся не более 3 дней"
                ),
            )

    try:
        (
            remnawave_user,
            client_id,
        ) = await load_remnawave_user(
            telegram_id=telegram_user.id,
            user=user,
        )

    except RemnawaveError as exc:
        logger.warning(
            "Не удалось получить пользователя "
            "Remnawave для продления "
            "telegram_id=%s: %s",
            telegram_user.id,
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "Не удалось получить данные "
                "подписки из Remnawave"
            ),
        ) from exc

    if not remnawave_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Подписка Remnawave не найдена",
        )

    base_expire = expire if expire and expire > now else now
    target_expire = base_expire + timedelta(days=settings.access_days)

    try:
        access = await asyncio.to_thread(
            api.provision_access,
            telegram_id=telegram_user.id,
            days=settings.access_days,
            existing_user_uuid=client_id,
            existing_subscription_url=(
                user.get("link")
            ),
            expire_at=target_expire,
        )

    except RemnawaveError as exc:
        logger.warning(
            "Ошибка продления Remnawave "
            "telegram_id=%s: %s",
            telegram_user.id,
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Не удалось продлить подписку",
        ) from exc

    new_expire = (
        normalize_datetime(
            access.get("expire_at")
        )
        or target_expire
    )

    subscription_url = (
        access.get(
            "subscription_url"
        )
        or user.get("link")
    )

    resolved_client_id = (
        access.get("user_uuid")
        or client_id
    )

    if resolved_client_id:
        await asyncio.to_thread(
            set_client_id,
            telegram_user.id,
            str(resolved_client_id),
        )

    from db import extend_subscription

    await asyncio.to_thread(
        extend_subscription,
        user_id=telegram_user.id,
        days=settings.access_days,
        client_id=(
            str(resolved_client_id)
            if resolved_client_id
            else None
        ),
        link=subscription_url,
        expire_at=new_expire,
    )

    return {
        "success": True,
        "status": "active",
        "expire": new_expire,
        "subscription_url": (
            subscription_url
        ),
        "days_added": (
            settings.access_days
        ),
    }
