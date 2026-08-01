from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings

settings = get_settings()
database_engine: AsyncEngine = create_async_engine(
    settings.database_url,
    pool_pre_ping=True,
)
database_session_factory = async_sessionmaker(
    database_engine,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_database_session() -> AsyncIterator[AsyncSession]:
    async with database_session_factory() as session:
        yield session
