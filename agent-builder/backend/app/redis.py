from collections.abc import AsyncIterator

from fastapi import HTTPException, status
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.config import get_settings

settings = get_settings()
redis_client: Redis = Redis.from_url(settings.redis_url, decode_responses=True)


async def get_redis_client() -> AsyncIterator[Redis]:
    try:
        await redis_client.ping()
    except RedisError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Redis is required for workflow execution and is unavailable",
        ) from error
    yield redis_client
