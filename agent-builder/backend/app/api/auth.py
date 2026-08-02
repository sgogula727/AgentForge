from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import SESSION_COOKIE, CurrentUser, create_session
from app.config import Settings, get_settings
from app.database import get_database_session
from app.models import User
from app.schemas.auth import LoginRequest, UserRead

router = APIRouter(prefix="/auth", tags=["authentication"])
DatabaseSession = Annotated[AsyncSession, Depends(get_database_session)]
SettingsDependency = Annotated[Settings, Depends(get_settings)]


@router.post("/login", response_model=UserRead)
async def login(
    payload: LoginRequest,
    response: Response,
    session: DatabaseSession,
    settings: SettingsDependency,
) -> User:
    email = payload.email.strip().lower()
    user = await session.scalar(select(User).where(User.email == email))
    if user is None:
        user_count = await session.scalar(select(func.count()).select_from(User))
        user = (
            await session.scalar(
                select(User).where(User.email.endswith("@mvp.local")).limit(1)
            )
            if user_count == 1
            else None
        )
        if user is None:
            user = User(email=email)
            session.add(user)
        else:
            user.email = email
        await session.commit()
        await session.refresh(user)
    response.set_cookie(
        SESSION_COOKIE,
        create_session(user.id, settings),
        max_age=settings.auth_session_hours * 3600,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="lax",
        path="/",
    )
    return user


@router.get("/me", response_model=UserRead)
async def current_user(user: CurrentUser) -> User:
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/")
