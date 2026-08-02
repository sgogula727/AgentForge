import asyncio
from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import cast
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pytest import MonkeyPatch
from redis.asyncio import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.agents import run_agent
from app.main import app
from app.providers import ModelProvider
from app.redis import get_redis_client
from app.schemas import AgentRunRequest
from app.services import ExecutionRunFailed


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


def test_run_route_returns_structured_execution_failure(
    monkeypatch: MonkeyPatch,
) -> None:
    execution_id = uuid4()
    agent = SimpleNamespace(id=uuid4())

    class FakeSession:
        async def get(self, model: object, identity: object) -> object:
            return agent

    async def fail_run(*args: object, **kwargs: object) -> object:
        raise ExecutionRunFailed(
            execution_id,
            "String should have at least 1 character",
        )

    monkeypatch.setattr("app.api.agents.ExecutionService.run", fail_run)

    with pytest.raises(HTTPException) as captured:
        asyncio.run(
            run_agent(
                agent.id,
                AgentRunRequest(input="Hello"),
                cast(AsyncSession, FakeSession()),
                cast(Redis, object()),
                cast(ModelProvider, object()),
                None,
            )
        )

    assert captured.value.status_code == 422
    detail = cast(dict[str, str], captured.value.detail)
    assert detail == {
        "executionId": str(execution_id),
        "status": "failed",
        "error": "String should have at least 1 character",
    }
