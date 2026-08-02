from collections.abc import Awaitable
from typing import Annotated, Any, cast

from fastapi import Depends, HTTPException, Request, Response, status
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.config import get_settings
from app.redis import get_redis_client

RedisClient = Annotated[Redis, Depends(get_redis_client)]
RATE_LIMIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
local ttl = redis.call('TTL', KEYS[1])
return {count, ttl}
"""


async def enforce_workflow_rate_limit(
    request: Request,
    response: Response,
    redis: RedisClient,
) -> None:
    settings = get_settings()
    client_host = request.client.host if request.client is not None else "unknown"
    key = f"rate-limit:workflow:{client_host}"
    try:
        result = await cast(
            Awaitable[Any],
            redis.eval(
                RATE_LIMIT_SCRIPT,
                1,
                key,
                str(settings.rate_limit_window_seconds),
            ),
        )
    except RedisError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Redis is required for rate limiting and is unavailable",
        ) from error
    count, ttl = int(result[0]), max(0, int(result[1]))
    remaining = max(0, settings.rate_limit_requests - count)
    response.headers["X-RateLimit-Limit"] = str(settings.rate_limit_requests)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    response.headers["X-RateLimit-Reset"] = str(ttl)
    if count > settings.rate_limit_requests:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Workflow request rate limit exceeded",
            headers={"Retry-After": str(ttl)},
        )
