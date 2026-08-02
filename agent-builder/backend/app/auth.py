import base64
import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_database_session
from app.models import User

SESSION_COOKIE = "agent_builder_session"


def create_session(user_id: UUID, settings: Settings) -> str:
    expires_at = datetime.now(UTC) + timedelta(hours=settings.auth_session_hours)
    payload = json.dumps(
        {"userId": str(user_id), "expiresAt": int(expires_at.timestamp())},
        separators=(",", ":"),
    ).encode()
    encoded = base64.urlsafe_b64encode(payload).rstrip(b"=")
    signature = hmac.new(
        settings.auth_secret.get_secret_value().encode(), encoded, hashlib.sha256
    ).digest()
    encoded_signature = base64.urlsafe_b64encode(signature).rstrip(b"=").decode()
    return f"{encoded.decode()}.{encoded_signature}"


def read_session(value: str, settings: Settings) -> UUID | None:
    try:
        encoded, supplied_signature = value.split(".", 1)
        encoded_bytes = encoded.encode()
        expected = hmac.new(
            settings.auth_secret.get_secret_value().encode(),
            encoded_bytes,
            hashlib.sha256,
        ).digest()
        signature = base64.urlsafe_b64decode(_padding(supplied_signature))
        if not hmac.compare_digest(signature, expected):
            return None
        payload = json.loads(base64.urlsafe_b64decode(_padding(encoded)))
        if not isinstance(payload, dict) or not _valid_expiration(payload):
            return None
        return UUID(str(payload["userId"]))
    except (KeyError, TypeError, ValueError, json.JSONDecodeError):
        return None


async def get_current_user(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_database_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> User:
    value = request.cookies.get(SESSION_COOKIE, "")
    user_id = read_session(value, settings)
    user = await session.get(User, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    return user


def _padding(value: str) -> str:
    return value + "=" * (-len(value) % 4)


def _valid_expiration(payload: dict[str, Any]) -> bool:
    expiration = payload.get("expiresAt")
    return isinstance(expiration, int) and expiration > int(
        datetime.now(UTC).timestamp()
    )


CurrentUser = Annotated[User, Depends(get_current_user)]
