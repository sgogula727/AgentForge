import asyncio
from collections.abc import AsyncIterator
from typing import cast

import pytest
from fastapi import HTTPException
from pytest import MonkeyPatch
from redis.asyncio import Redis
from redis.exceptions import ConnectionError as RedisConnectionError

from app.main import app
from app.redis import get_redis_client


class UnavailableRedis:
    async def ping(self) -> bool:
        raise RedisConnectionError("unavailable")


def test_execution_routes_are_registered() -> None:
    paths = app.openapi()["paths"]

    assert "post" in paths["/api/agents/{agent_id}/run"]
    assert "get" in paths["/api/executions/{execution_id}"]
    assert "get" in paths["/api/agents/{agent_id}/executions"]


def test_redis_dependency_returns_clear_unavailable_error(
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.redis.redis_client", cast(Redis, UnavailableRedis()))
    dependency: AsyncIterator[Redis] = get_redis_client()

    async def resolve_dependency() -> Redis:
        return await anext(dependency)

    with pytest.raises(HTTPException) as captured:
        asyncio.run(resolve_dependency())

    assert captured.value.status_code == 503
    assert captured.value.detail == (
        "Redis is required for workflow execution and is unavailable"
    )
