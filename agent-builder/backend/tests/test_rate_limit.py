import asyncio
from typing import Any, cast

import pytest
from fastapi import HTTPException, Response
from pytest import MonkeyPatch
from redis.asyncio import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from starlette.requests import Request

from app.config import get_settings
from app.rate_limit import enforce_workflow_rate_limit


class FakeRateLimitRedis:
    def __init__(
        self, results: list[list[int]] | None = None, error: Exception | None = None
    ) -> None:
        self.results = results or []
        self.error = error
        self.calls: list[tuple[Any, ...]] = []

    async def eval(self, *args: Any) -> list[int]:
        self.calls.append(args)
        if self.error is not None:
            raise self.error
        return self.results.pop(0)


def request() -> Request:
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/",
            "headers": [],
            "client": ("203.0.113.5", 1234),
        }
    )


def test_allows_requests_and_sets_limit_headers(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("RATE_LIMIT_REQUESTS", "2")
    monkeypatch.setenv("RATE_LIMIT_WINDOW_SECONDS", "60")
    get_settings.cache_clear()
    redis = FakeRateLimitRedis(results=[[1, 60]])
    response = Response()

    asyncio.run(
        enforce_workflow_rate_limit(
            request(),
            response,
            cast(Redis, redis),
        )
    )

    assert response.headers["X-RateLimit-Limit"] == "2"
    assert response.headers["X-RateLimit-Remaining"] == "1"
    assert response.headers["X-RateLimit-Reset"] == "60"
    assert "203.0.113.5" in redis.calls[0][2]
    get_settings.cache_clear()


def test_rejects_requests_over_limit(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("RATE_LIMIT_REQUESTS", "2")
    get_settings.cache_clear()
    redis = FakeRateLimitRedis(results=[[3, 42]])

    with pytest.raises(HTTPException) as captured:
        asyncio.run(
            enforce_workflow_rate_limit(
                request(),
                Response(),
                cast(Redis, redis),
            )
        )

    assert captured.value.status_code == 429
    assert captured.value.headers == {"Retry-After": "42"}
    get_settings.cache_clear()


def test_returns_clear_error_when_redis_fails() -> None:
    redis = FakeRateLimitRedis(error=RedisConnectionError("unavailable"))

    with pytest.raises(HTTPException) as captured:
        asyncio.run(
            enforce_workflow_rate_limit(
                request(),
                Response(),
                cast(Redis, redis),
            )
        )

    assert captured.value.status_code == 503
    assert (
        captured.value.detail
        == "Redis is required for rate limiting and is unavailable"
    )
