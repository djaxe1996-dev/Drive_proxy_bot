from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import jwt
import psycopg
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from pydantic import BaseModel, EmailStr, Field

from db import (
    create_email_user,
    create_refresh_session,
    create_telegram_user,
    create_verification_code,
    get_active_refresh_session,
    get_active_verification_code,
    get_user,
    get_user_by_email,
    get_user_by_id,
    increment_verification_attempts,
    link_telegram_to_account,
    revoke_all_refresh_sessions,
    revoke_refresh_session,
    update_email_user_password,
    verify_user_email,
)
from services.email_service import send_verification_code
from services.password import (
    hash_password,
    verify_password,
)
from services.token_service import (
    create_access_token,
    create_refresh_token,
    decode_token,
)
from services.verification import (
    generate_verification_code,
    hash_verification_code,
    verify_verification_code,
)

from services.telegram_auth import (
    TelegramAuthError,
    validate_telegram_init_data,
)


router = APIRouter(
    prefix="/api/auth",
    tags=["auth"],
)

bearer_scheme = HTTPBearer()


# =========================================================
# MODELS
# =========================================================

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(
        min_length=8,
        max_length=128,
    )
    password_confirm: str = Field(
        min_length=8,
        max_length=128,
    )


class RegisterResponse(BaseModel):
    success: bool
    message: str
    verification_required: bool


class VerifyEmailRequest(BaseModel):
    email: EmailStr
    code: str = Field(
        min_length=6,
        max_length=6,
    )


class VerifyEmailResponse(BaseModel):
    success: bool
    message: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(
        min_length=8,
        max_length=128,
    )


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class TelegramLoginRequest(BaseModel):
    init_data: str = Field(min_length=1)


class LinkTelegramRequest(BaseModel):
    init_data: str = Field(min_length=1)


class MessageResponse(BaseModel):
    success: bool
    message: str


class MeResponse(BaseModel):
    id: int
    telegram_id: int | None
    email: EmailStr | None
    email_verified: bool
    status: str
    expire: datetime | None
    client_id: str | None
    link: str | None


# =========================================================
# TOKEN HELPERS
# =========================================================

def _extract_refresh_data(
    refresh_token: str,
) -> tuple[dict, int, str, datetime]:
    """
    Проверяет refresh JWT и возвращает:
    payload, account_id, jti, expires_at
    """

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Недействительный или истекший refresh token",
    )

    try:
        payload = decode_token(refresh_token)

    except jwt.PyJWTError as exc:
        raise credentials_exception from exc

    if payload.get("type") != "refresh":
        raise credentials_exception

    account_id = payload.get("sub")
    jti = payload.get("jti")
    exp = payload.get("exp")

    if not account_id or not jti or not exp:
        raise credentials_exception

    try:
        account_id_int = int(account_id)
        expires_at = datetime.fromtimestamp(
            int(exp),
            tz=timezone.utc,
        )

    except (TypeError, ValueError, OSError) as exc:
        raise credentials_exception from exc

    return (
        payload,
        account_id_int,
        str(jti),
        expires_at,
    )


async def _create_token_pair(
    account_id: int,
) -> TokenResponse:
    """
    Создаёт access + refresh и сохраняет
    refresh-сессию в PostgreSQL.
    """

    access_token = create_access_token(
        account_id
    )

    refresh_token = create_refresh_token(
        account_id
    )

    (
        _,
        refresh_account_id,
        jti,
        expires_at,
    ) = _extract_refresh_data(
        refresh_token
    )

    await asyncio.to_thread(
        create_refresh_session,
        refresh_account_id,
        jti,
        expires_at,
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
    )


# =========================================================
# REGISTER
# =========================================================

@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: RegisterRequest,
) -> RegisterResponse:
    if data.password != data.password_confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пароли не совпадают",
        )

    clean_email = str(
        data.email
    ).lower().strip()

    existing_user = await asyncio.to_thread(
        get_user_by_email,
        clean_email,
    )

    password_hash = await asyncio.to_thread(
        hash_password,
        data.password,
    )

    if existing_user:
        if existing_user.get(
            "email_verified"
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Пользователь с таким email "
                    "уже зарегистрирован"
                ),
            )

        await asyncio.to_thread(
            update_email_user_password,
            existing_user["id"],
            password_hash,
        )

        user = existing_user

    else:
        try:
            user = await asyncio.to_thread(
                create_email_user,
                clean_email,
                password_hash,
            )

        except psycopg.IntegrityError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Пользователь с таким email "
                    "уже существует"
                ),
            ) from exc

    code = generate_verification_code()

    code_hash = hash_verification_code(
        code
    )

    expires_at = (
        datetime.now(timezone.utc)
        + timedelta(minutes=10)
    )

    await asyncio.to_thread(
        create_verification_code,
        user["id"],
        code_hash,
        expires_at,
    )

    try:
        await asyncio.to_thread(
            send_verification_code,
            clean_email,
            code,
        )

    except Exception as exc:
        raise HTTPException(
            status_code=(
                status.HTTP_503_SERVICE_UNAVAILABLE
            ),
            detail=(
                "Не удалось отправить "
                "код подтверждения"
            ),
        ) from exc

    return RegisterResponse(
        success=True,
        message=(
            "Код подтверждения отправлен на email"
        ),
        verification_required=True,
    )


# =========================================================
# VERIFY EMAIL
# =========================================================

@router.post(
    "/verify-email",
    response_model=VerifyEmailResponse,
)
async def verify_email(
    data: VerifyEmailRequest,
) -> VerifyEmailResponse:
    clean_email = str(
        data.email
    ).lower().strip()

    user = await asyncio.to_thread(
        get_user_by_email,
        clean_email,
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )

    if user.get("email_verified"):
        return VerifyEmailResponse(
            success=True,
            message="Email уже подтвержден",
        )

    verification = await asyncio.to_thread(
        get_active_verification_code,
        user["id"],
    )

    if not verification:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Активный код подтверждения "
                "не найден"
            ),
        )

    now = datetime.now(timezone.utc)

    if verification["expires_at"] < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Срок действия кода истек",
        )

    if verification["attempts"] >= 5:
        raise HTTPException(
            status_code=(
                status.HTTP_429_TOO_MANY_REQUESTS
            ),
            detail=(
                "Превышено количество попыток"
            ),
        )

    is_valid = verify_verification_code(
        data.code,
        verification["code_hash"],
    )

    if not is_valid:
        await asyncio.to_thread(
            increment_verification_attempts,
            verification["id"],
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный код подтверждения",
        )

    await asyncio.to_thread(
        verify_user_email,
        user["id"],
        verification["id"],
    )

    return VerifyEmailResponse(
        success=True,
        message="Email успешно подтвержден",
    )


# =========================================================
# LOGIN
# =========================================================

@router.post(
    "/login",
    response_model=TokenResponse,
)
async def login(
    data: LoginRequest,
) -> TokenResponse:
    clean_email = str(
        data.email
    ).lower().strip()

    user = await asyncio.to_thread(
        get_user_by_email,
        clean_email,
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
        )

    if not user.get("password_hash"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "Для этого аккаунта "
                "не настроен вход по паролю"
            ),
        )

    if not user.get("email_verified"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Сначала подтвердите email",
        )

    password_is_valid = await asyncio.to_thread(
        verify_password,
        data.password,
        user["password_hash"],
    )

    if not password_is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
        )

    return await _create_token_pair(
        user["id"]
    )


# =========================================================
# REFRESH
# =========================================================

@router.post(
    "/refresh",
    response_model=TokenResponse,
)
async def refresh_tokens(
    data: RefreshRequest,
) -> TokenResponse:
    (
        _,
        account_id,
        jti,
        _,
    ) = _extract_refresh_data(
        data.refresh_token
    )

    # Проверяем наличие активной сессии в БД.
    session = await asyncio.to_thread(
        get_active_refresh_session,
        jti,
    )

    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "Refresh-сессия недействительна "
                "или была завершена"
            ),
        )

    # Защита от несоответствия владельца токена.
    if session["account_id"] != account_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недействительный refresh token",
        )

    user = await asyncio.to_thread(
        get_user_by_id,
        account_id,
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден",
        )

    # Rotation:
    # старый refresh становится недействительным.
    await asyncio.to_thread(
        revoke_refresh_session,
        jti,
    )

    # Создаём новую пару и новую refresh-сессию.
    return await _create_token_pair(
        user["id"]
    )


# =========================================================
# LOGOUT
# =========================================================

@router.post(
    "/logout",
    response_model=MessageResponse,
)
async def logout(
    data: LogoutRequest,
) -> MessageResponse:
    (
        _,
        _,
        jti,
        _,
    ) = _extract_refresh_data(
        data.refresh_token
    )

    await asyncio.to_thread(
        revoke_refresh_session,
        jti,
    )

    return MessageResponse(
        success=True,
        message="Вы успешно вышли из аккаунта",
    )


# =========================================================
# CURRENT USER
# =========================================================

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    ),
) -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=(
            "Недействительный или истекший токен"
        ),
        headers={
            "WWW-Authenticate": "Bearer",
        },
    )

    token = credentials.credentials

    try:
        payload = decode_token(token)

    except jwt.PyJWTError as exc:
        raise credentials_exception from exc

    if payload.get("type") != "access":
        raise credentials_exception

    account_id = payload.get("sub")

    if not account_id:
        raise credentials_exception

    try:
        account_id_int = int(account_id)

    except (TypeError, ValueError) as exc:
        raise credentials_exception from exc

    user = await asyncio.to_thread(
        get_user_by_id,
        account_id_int,
    )

    if not user:
        raise credentials_exception

    return user


# =========================================================
# LOGOUT ALL
# =========================================================

@router.post(
    "/logout-all",
    response_model=MessageResponse,
)
async def logout_all(
    user: dict = Depends(get_current_user),
) -> MessageResponse:
    revoked_count = await asyncio.to_thread(
        revoke_all_refresh_sessions,
        user["id"],
    )

    return MessageResponse(
        success=True,
        message=(
            f"Завершено сессий: {revoked_count}"
        ),
    )



# =========================================================
# TELEGRAM LOGIN
# =========================================================

@router.post(
    "/telegram",
    response_model=TokenResponse,
)
async def telegram_login(
    data: TelegramLoginRequest,
) -> TokenResponse:
    try:
        telegram_user = validate_telegram_init_data(
            data.init_data,
        )
    except TelegramAuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    user = await asyncio.to_thread(
        get_user,
        telegram_user.id,
    )

    if not user:
        user = await asyncio.to_thread(
            create_telegram_user,
            telegram_user.id,
        )

    return await _create_token_pair(
        user["id"],
    )


# =========================================================
# LINK TELEGRAM
# =========================================================

@router.post(
    "/link-telegram",
    response_model=MessageResponse,
)
async def link_telegram(
    data: LinkTelegramRequest,
    user: dict = Depends(get_current_user),
) -> MessageResponse:
    try:
        telegram_user = validate_telegram_init_data(
            data.init_data,
        )
    except TelegramAuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    try:
        await asyncio.to_thread(
            link_telegram_to_account,
            user["id"],
            telegram_user.id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    return MessageResponse(
        success=True,
        message="Telegram успешно привязан к аккаунту",
    )


# =========================================================
# ME
# =========================================================

@router.get(
    "/me",
    response_model=MeResponse,
)
async def me(
    user: dict = Depends(get_current_user),
) -> MeResponse:
    return MeResponse(
        id=user["id"],
        telegram_id=user.get("telegram_id"),
        email=user.get("email"),
        email_verified=user["email_verified"],
        status=user["status"],
        expire=user.get("expire"),
        client_id=user.get("client_id"),
        link=user.get("link"),
    )