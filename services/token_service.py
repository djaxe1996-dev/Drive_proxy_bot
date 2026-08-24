from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

import jwt

from config import settings


def create_access_token(account_id: int) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(account_id),
        "type": "access",
        "iat": now,
        "exp": now + timedelta(
            minutes=settings.jwt_access_minutes
        ),
        "jti": str(uuid4()),
    }

    return jwt.encode(
        payload,
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(account_id: int) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(account_id),
        "type": "refresh",
        "iat": now,
        "exp": now + timedelta(
            days=settings.jwt_refresh_days
        ),
        "jti": str(uuid4()),
    }

    return jwt.encode(
        payload,
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
    )