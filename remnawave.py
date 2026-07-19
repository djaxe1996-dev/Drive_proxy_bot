from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx

from config import settings


class RemnawaveError(Exception):
    pass


class RemnawaveHTTPError(RemnawaveError):
    def __init__(self, message: str, status_code: int, body: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.body = body


class RemnawaveAPI:
    def __init__(self) -> None:
        self.client = httpx.Client(
            base_url=settings.remnawave_base_url,
            verify=settings.remnawave_verify_tls,
            follow_redirects=True,
            timeout=30.0,
            headers=self._build_headers(),
        )

    def _build_headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        token_header = settings.remnawave_api_token_header.strip()
        if token_header.lower() == "authorization":
            headers[token_header] = f"Bearer {settings.remnawave_api_token}"
        else:
            headers[token_header] = settings.remnawave_api_token

        if settings.remnawave_api_key:
            headers["X-Api-Key"] = settings.remnawave_api_key

        return headers

    def close(self) -> None:
        self.client.close()

    def _request(self, method: str, url: str, action: str, **kwargs) -> dict:
        try:
            response = self.client.request(method, url, **kwargs)
        except httpx.HTTPError as exc:
            raise RemnawaveError(f"{action}: network error - {exc}") from exc

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise RemnawaveHTTPError(
                f"{action}: HTTP {response.status_code} - {response.text}",
                status_code=response.status_code,
                body=response.text,
            ) from exc

        try:
            payload = response.json()
        except ValueError as exc:
            raise RemnawaveError(f"{action}: invalid JSON - {response.text}") from exc

        if isinstance(payload, dict) and payload.get("success") is False:
            raise RemnawaveError(f"{action}: {payload.get('message') or payload.get('msg') or response.text}")

        return payload

    def _build_username(self, telegram_id: int) -> str:
        return f"tg_{telegram_id}"

    def _build_expire_at(self, days: int) -> str:
        expire_at = datetime.now(UTC) + timedelta(days=days)
        return expire_at.isoformat().replace("+00:00", "Z")

    def _build_subscription_link(self, response: dict, fallback_url: str | None = None) -> str:
        subscription_url = response.get("subscriptionUrl")
        if subscription_url:
            return subscription_url

        short_uuid = response.get("shortUuid")
        if short_uuid:
            return f"{settings.remnawave_subscription_base_url}{settings.remnawave_subscription_path}/{short_uuid}"

        if fallback_url:
            return fallback_url

        raise RemnawaveError("subscription URL was not returned by API")

    def create_user(self, telegram_id: int, days: int) -> dict:
        username = self._build_username(telegram_id)
        payload = {
            "username": username,
            "status": "ACTIVE",
            "expireAt": self._build_expire_at(days),
            "telegramId": telegram_id,
            "trafficLimitBytes": 0,
            "description": f"Created by Telegram bot for user {telegram_id}",
        }

        if settings.remnawave_internal_squad_uuids:
            payload["activeInternalSquads"] = settings.remnawave_internal_squad_uuids

        if settings.remnawave_external_squad_uuid:
            payload["externalSquadUuid"] = settings.remnawave_external_squad_uuid

        api_response = self._request(
            "POST",
            settings.remnawave_users_create_path,
            "create_user",
            json=payload,
        )

        response = api_response.get("response", api_response)
        if not isinstance(response, dict):
            raise RemnawaveError("create_user: unexpected API response")

        user_uuid = response.get("uuid")
        if not user_uuid:
            raise RemnawaveError("create_user: user uuid was not returned by API")

        return {
            "user_uuid": user_uuid,
            "username": response.get("username", payload["username"]),
            "short_uuid": response.get("shortUuid"),
            "subscription_url": self._build_subscription_link(response),
            "expire_at": response.get("expireAt", payload["expireAt"]),
            "raw_user": response,
        }

    def update_user(
        self,
        days: int,
        *,
        user_uuid: str | None = None,
        username: str | None = None,
        fallback_subscription_url: str | None = None,
    ) -> dict:
        if not user_uuid and not username:
            raise RemnawaveError("update_user: user_uuid or username is required")

        payload = {
            "status": "ACTIVE",
            "expireAt": self._build_expire_at(days),
            "trafficLimitBytes": 0,
        }

        if user_uuid:
            payload["uuid"] = user_uuid
        if username:
            payload["username"] = username
        if settings.remnawave_internal_squad_uuids:
            payload["activeInternalSquads"] = settings.remnawave_internal_squad_uuids
        if settings.remnawave_external_squad_uuid:
            payload["externalSquadUuid"] = settings.remnawave_external_squad_uuid

        api_response = self._request(
            "PATCH",
            settings.remnawave_users_update_path,
            "update_user",
            json=payload,
        )
        response = api_response.get("response", api_response)
        if not isinstance(response, dict):
            raise RemnawaveError("update_user: unexpected API response")

        resolved_uuid = response.get("uuid") or user_uuid
        if not resolved_uuid:
            raise RemnawaveError("update_user: user uuid was not returned by API")

        return {
            "user_uuid": resolved_uuid,
            "username": response.get("username", username),
            "short_uuid": response.get("shortUuid"),
            "subscription_url": self._build_subscription_link(
                response,
                fallback_url=fallback_subscription_url,
            ),
            "expire_at": response.get("expireAt", payload["expireAt"]),
            "raw_user": response,
        }

    def provision_access(
        self,
        telegram_id: int,
        days: int,
        existing_user_uuid: str | None = None,
        existing_subscription_url: str | None = None,
    ) -> dict:
        username = self._build_username(telegram_id)

        if existing_user_uuid:
            return self.update_user(
                days,
                user_uuid=existing_user_uuid,
                username=username,
                fallback_subscription_url=existing_subscription_url,
            )

        try:
            return self.create_user(telegram_id=telegram_id, days=days)
        except RemnawaveHTTPError as exc:
            body = exc.body.lower()
            if exc.status_code not in {400, 409} and "already exists" not in body and "duplicate" not in body:
                raise

        return self.update_user(
            days,
            username=username,
            fallback_subscription_url=existing_subscription_url,
        )


api = RemnawaveAPI()
