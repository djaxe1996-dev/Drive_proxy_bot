from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx

from config import settings


class RemnawaveError(Exception):
    pass


class RemnawaveHTTPError(RemnawaveError):
    def __init__(
        self,
        message: str,
        status_code: int,
        body: str,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.body = body


def bytes_to_gb(
    value: int | float | None,
) -> float:
    if not value:
        return 0.0

    return round(
        float(value)
        / 1024
        / 1024
        / 1024,
        2,
    )


class RemnawaveAPI:
    def __init__(self) -> None:
        self.client = httpx.Client(
            base_url=settings.remnawave_base_url,
            verify=settings.remnawave_verify_tls,
            follow_redirects=True,
            timeout=30.0,
            headers=self._build_headers(),
        )

    def _build_headers(
        self,
    ) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        token_header = (
            settings.remnawave_api_token_header.strip()
        )

        if token_header.lower() == "authorization":
            headers[token_header] = (
                f"Bearer {settings.remnawave_api_token}"
            )
        else:
            headers[token_header] = (
                settings.remnawave_api_token
            )

        if settings.remnawave_api_key:
            headers["X-Api-Key"] = (
                settings.remnawave_api_key
            )

        return headers

    def close(self) -> None:
        self.client.close()

    def _request(
        self,
        method: str,
        url: str,
        action: str,
        **kwargs,
    ) -> dict:
        try:
            response = self.client.request(
                method,
                url,
                **kwargs,
            )

        except httpx.HTTPError as exc:
            raise RemnawaveError(
                f"{action}: network error - {exc}"
            ) from exc

        try:
            response.raise_for_status()

        except httpx.HTTPStatusError as exc:
            raise RemnawaveHTTPError(
                (
                    f"{action}: "
                    f"HTTP {response.status_code} - "
                    f"{response.text}"
                ),
                status_code=response.status_code,
                body=response.text,
            ) from exc

        try:
            payload = response.json()

        except ValueError as exc:
            raise RemnawaveError(
                (
                    f"{action}: "
                    f"invalid JSON - "
                    f"{response.text}"
                )
            ) from exc

        if (
            isinstance(payload, dict)
            and payload.get("success") is False
        ):
            error_message = (
                payload.get("message")
                or payload.get("msg")
                or response.text
            )

            raise RemnawaveError(
                f"{action}: {error_message}"
            )

        return payload

    def _build_username(
        self,
        telegram_id: int,
    ) -> str:
        return f"tg_{telegram_id}"

    def _build_expire_at(
        self,
        days: int,
    ) -> str:
        expire_at = (
            datetime.now(UTC)
            + timedelta(days=days)
        )

        return (
            expire_at
            .isoformat()
            .replace("+00:00", "Z")
        )

    def _normalize_expire_at(
        self,
        expire_at: datetime | str,
    ) -> str:
        if isinstance(
            expire_at,
            datetime,
        ):
            if expire_at.tzinfo is None:
                expire_at = expire_at.replace(
                    tzinfo=UTC,
                )

            return (
                expire_at
                .astimezone(UTC)
                .isoformat()
                .replace(
                    "+00:00",
                    "Z",
                )
            )

        return str(expire_at)

    def _build_subscription_link(
        self,
        response: dict,
        fallback_url: str | None = None,
    ) -> str:
        subscription_url = response.get(
            "subscriptionUrl"
        )

        if subscription_url:
            return subscription_url

        short_uuid = response.get(
            "shortUuid"
        )

        if short_uuid:
            return (
                f"{settings.remnawave_subscription_base_url}"
                f"{settings.remnawave_subscription_path}/"
                f"{short_uuid}"
            )

        if fallback_url:
            return fallback_url

        raise RemnawaveError(
            "subscription URL was not returned by API"
        )

    # =====================================================
    # CREATE USER
    # =====================================================

    def create_user(
        self,
        telegram_id: int,
        days: int,
        *,
        expire_at: datetime | str | None = None,
    ) -> dict:
        username = self._build_username(
            telegram_id
        )

        resolved_expire_at = (
            self._build_expire_at(days)
            if expire_at is None
            else self._normalize_expire_at(
                expire_at
            )
        )

        payload = {
            "username": username,
            "status": "ACTIVE",
            "expireAt": resolved_expire_at,
            "telegramId": telegram_id,
            "trafficLimitBytes": 0,
            "description": (
                "Created by Telegram bot "
                f"for user {telegram_id}"
            ),
        }

        if settings.remnawave_internal_squad_uuids:
            payload[
                "activeInternalSquads"
            ] = (
                settings.remnawave_internal_squad_uuids
            )

        if settings.remnawave_external_squad_uuid:
            payload[
                "externalSquadUuid"
            ] = (
                settings.remnawave_external_squad_uuid
            )

        api_response = self._request(
            "POST",
            settings.remnawave_users_create_path,
            "create_user",
            json=payload,
        )

        response = api_response.get(
            "response",
            api_response,
        )

        if not isinstance(
            response,
            dict,
        ):
            raise RemnawaveError(
                "create_user: unexpected API response"
            )

        user_uuid = response.get(
            "uuid"
        )

        if not user_uuid:
            raise RemnawaveError(
                "create_user: user uuid "
                "was not returned by API"
            )

        return {
            "user_uuid":
                user_uuid,

            "username":
                response.get(
                    "username",
                    payload["username"],
                ),

            "short_uuid":
                response.get(
                    "shortUuid"
                ),

            "subscription_url":
                self._build_subscription_link(
                    response
                ),

            "expire_at":
                response.get(
                    "expireAt",
                    resolved_expire_at,
                ),

            "raw_user":
                response,
        }

    # =====================================================
    # UPDATE USER
    # =====================================================

    def update_user(
        self,
        days: int,
        *,
        user_uuid: str | None = None,
        username: str | None = None,
        fallback_subscription_url: (
            str | None
        ) = None,
        expire_at: datetime | str | None = None,
    ) -> dict:
        if not user_uuid and not username:
            raise RemnawaveError(
                "update_user: "
                "user_uuid or username is required"
            )

        resolved_expire_at = (
            self._build_expire_at(days)
            if expire_at is None
            else self._normalize_expire_at(
                expire_at
            )
        )

        payload = {
            "status":
                "ACTIVE",

            "expireAt":
                resolved_expire_at,

            "trafficLimitBytes":
                0,
        }

        if user_uuid:
            payload["uuid"] = user_uuid

        if username:
            payload["username"] = username

        if settings.remnawave_internal_squad_uuids:
            payload[
                "activeInternalSquads"
            ] = (
                settings.remnawave_internal_squad_uuids
            )

        if settings.remnawave_external_squad_uuid:
            payload[
                "externalSquadUuid"
            ] = (
                settings.remnawave_external_squad_uuid
            )

        api_response = self._request(
            "PATCH",
            settings.remnawave_users_update_path,
            "update_user",
            json=payload,
        )

        response = api_response.get(
            "response",
            api_response,
        )

        if not isinstance(
            response,
            dict,
        ):
            raise RemnawaveError(
                "update_user: unexpected API response"
            )

        resolved_uuid = (
            response.get("uuid")
            or user_uuid
        )

        if not resolved_uuid:
            raise RemnawaveError(
                "update_user: user uuid "
                "was not returned by API"
            )

        return {
            "user_uuid":
                resolved_uuid,

            "username":
                response.get(
                    "username",
                    username,
                ),

            "short_uuid":
                response.get(
                    "shortUuid"
                ),

            "subscription_url":
                self._build_subscription_link(
                    response,
                    fallback_url=(
                        fallback_subscription_url
                    ),
                ),

            "expire_at":
                response.get(
                    "expireAt",
                    resolved_expire_at,
                ),

            "raw_user":
                response,
        }

    # =====================================================
    # GET USER BY UUID
    # =====================================================

    def get_user_by_uuid(
        self,
        user_uuid: str,
    ) -> dict:
        if not user_uuid:
            raise RemnawaveError(
                "get_user_by_uuid: "
                "user_uuid is required"
            )

        base_path = (
            settings
            .remnawave_users_get_path
            .rstrip("/")
        )

        api_response = self._request(
            "GET",
            f"{base_path}/{user_uuid}",
            "get_user_by_uuid",
        )

        response = api_response.get(
            "response",
            api_response,
        )

        if not isinstance(
            response,
            dict,
        ):
            raise RemnawaveError(
                "get_user_by_uuid: "
                "unexpected API response"
            )

        return response

    # =====================================================
    # GET USER BY USERNAME
    # =====================================================

    def get_user_by_username(
        self,
        username: str,
    ) -> dict:
        if not username:
            raise RemnawaveError(
                "get_user_by_username: "
                "username is required"
            )

        base_path = (
            settings
            .remnawave_users_get_path
            .rstrip("/")
        )

        api_response = self._request(
            "GET",
            (
                f"{base_path}"
                f"/by-username/"
                f"{username}"
            ),
            "get_user_by_username",
        )

        response = api_response.get(
            "response",
            api_response,
        )

        if not isinstance(
            response,
            dict,
        ):
            raise RemnawaveError(
                "get_user_by_username: "
                "unexpected API response"
            )

        return response

    # =====================================================
    # USER STATS
    # =====================================================

    def get_user_stats(
        self,
        user_uuid: str,
    ) -> dict:
        user = self.get_user_by_uuid(
            user_uuid
        )

        traffic_used_bytes = (
            user.get("usedTrafficBytes")
            or user.get("trafficUsedBytes")
            or user.get("usedTraffic")
            or user.get("userTraffic")
            or 0
        )

        traffic_limit_bytes = (
            user.get("trafficLimitBytes")
            or 0
        )

        device_count = (
            user.get(
                "hwidDevicesConnectedCount"
            )
            or user.get(
                "hwidDeviceCount"
            )
            or user.get(
                "deviceCount"
            )
            or 0
        )

        device_limit = (
            user.get(
                "hwidDeviceLimit"
            )
            or user.get(
                "deviceLimit"
            )
            or 1
        )

        return {
            "id":
                user.get("id"),

            "uuid":
                user.get("uuid"),

            "username":
                user.get("username"),

            "status":
                (
                    user.get("status")
                    or "UNKNOWN"
                ),

            "expire_at":
                user.get("expireAt"),

            "subscription_url":
                user.get(
                    "subscriptionUrl"
                ),

            "traffic_used_bytes":
                int(
                    traffic_used_bytes
                    or 0
                ),

            "traffic_limit_bytes":
                int(
                    traffic_limit_bytes
                    or 0
                ),

            "device_count":
                int(
                    device_count
                    or 0
                ),

            "device_limit":
                int(
                    device_limit
                    or 1
                ),

            "raw_user":
                user,
        }

    # =====================================================
    # HWID DEVICES
    # =====================================================

    def get_user_devices(
        self,
        user_id: int | str,
    ) -> list[dict]:
        if not user_id:
            raise RemnawaveError(
                "get_user_devices: "
                "user_id is required"
            )

        api_response = self._request(
            "GET",
            f"/api/hwid/devices/{user_id}",
            "get_user_devices",
        )

        response = api_response.get(
            "response",
            api_response,
        )

        if isinstance(
            response,
            list,
        ):
            return response

        if isinstance(
            response,
            dict,
        ):
            devices = (
                response.get(
                    "devices"
                )
                or response.get(
                    "items"
                )
                or response.get(
                    "records"
                )
                or response.get(
                    "data"
                )
            )

            if isinstance(
                devices,
                list,
            ):
                return devices

        raise RemnawaveError(
            "get_user_devices: "
            "unexpected API response"
        )

    def get_user_device_count(
        self,
        user_id: int | str,
    ) -> int:
        devices = self.get_user_devices(
            user_id
        )

        return len(devices)

    def reset_user_traffic(
        self,
        user_id: int | str,
    ) -> dict:
        if not user_id:
            raise RemnawaveError(
                "reset_user_traffic: "
                "user_id is required"
            )

        base_path = (
            settings
            .remnawave_users_get_path
            .rstrip("/")
        )

        api_response = self._request(
            "POST",
            f"{base_path}/{user_id}/actions/reset-traffic",
            "reset_user_traffic",
        )

        response = api_response.get(
            "response",
            api_response,
        )

        if isinstance(
            response,
            dict,
        ):
            return response

        return {
            "success": True,
        }

    def delete_user_device(
        self,
        *,
        user_id: int | str,
        hwid: str,
    ) -> dict:
        if not user_id:
            raise RemnawaveError(
                "delete_user_device: "
                "user_id is required"
            )

        if not hwid:
            raise RemnawaveError(
                "delete_user_device: "
                "hwid is required"
            )

        api_response = self._request(
            "POST",
            "/api/hwid/devices/delete",
            "delete_user_device",
            json={
                "userId":
                    user_id,

                "hwid":
                    hwid,
            },
        )

        response = api_response.get(
            "response",
            api_response,
        )

        if isinstance(
            response,
            dict,
        ):
            return response

        return {
            "success": True,
        }

    def delete_all_user_devices(
        self,
        user_id: int | str,
    ) -> dict:
        if not user_id:
            raise RemnawaveError(
                "delete_all_user_devices: "
                "user_id is required"
            )

        api_response = self._request(
            "POST",
            "/api/hwid/devices/delete-all",
            "delete_all_user_devices",
            json={
                "userId":
                    user_id,
            },
        )

        response = api_response.get(
            "response",
            api_response,
        )

        if isinstance(
            response,
            dict,
        ):
            return response

        return {
            "success": True,
        }

    # =====================================================
    # PROVISION ACCESS
    # =====================================================

    def provision_access(
        self,
        telegram_id: int,
        days: int,
        existing_user_uuid: (
            str | None
        ) = None,
        existing_subscription_url: (
            str | None
        ) = None,
        expire_at: datetime | str | None = None,
    ) -> dict:
        username = self._build_username(
            telegram_id
        )

        if existing_user_uuid:
            return self.update_user(
                days,
                user_uuid=(
                    existing_user_uuid
                ),
                username=username,
                fallback_subscription_url=(
                    existing_subscription_url
                ),
                expire_at=expire_at,
            )

        try:
            return self.create_user(
                telegram_id=telegram_id,
                days=days,
                expire_at=expire_at,
            )

        except RemnawaveHTTPError as exc:
            body = exc.body.lower()

            duplicate = (
                exc.status_code
                in {400, 409}
                or "already exists"
                in body
                or "duplicate"
                in body
            )

            if not duplicate:
                raise

        return self.update_user(
            days,
            username=username,
            fallback_subscription_url=(
                existing_subscription_url
            ),
            expire_at=expire_at,
        )


api = RemnawaveAPI()
