import asyncio
from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any, cast
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pytest import MonkeyPatch
from redis.asyncio import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.agents import run_agent
from app.auth import get_current_user
from app.database import get_database_session
from app.main import app
from app.providers import ModelProvider
from app.redis import get_redis_client
from app.schemas import AgentRunRequest
from app.services import ExecutionRunFailed


class UnavailableRedis:
    async def ping(self) -> bool:
        raise RedisConnectionError("unavailable")


class EmptyScalars:
    def all(self) -> list[object]:
        return []


class PaginationSession:
    user_id = uuid4()

    async def get(self, model: object, identity: object) -> object:
        return SimpleNamespace(id=identity, user_id=self.user_id)

    async def scalar(self, statement: object) -> int:
        return 21

    async def scalars(self, statement: object) -> EmptyScalars:
        return EmptyScalars()


def override_authenticated_user(user_id: object) -> None:
    async def override_user() -> object:
        return SimpleNamespace(id=user_id)

    app.dependency_overrides[get_current_user] = override_user


def test_execution_routes_are_registered() -> None:
    paths = app.openapi()["paths"]

    assert "post" in paths["/api/agents/{agent_id}/run"]
    assert "get" in paths["/api/executions/{execution_id}"]
    assert "get" in paths["/api/agents/{agent_id}/executions"]


def test_execution_history_is_paginated() -> None:
    async def override_session() -> AsyncIterator[PaginationSession]:
        yield PaginationSession()

    app.dependency_overrides[get_database_session] = override_session
    override_authenticated_user(PaginationSession.user_id)
    client = TestClient(app)
    try:
        response = client.get(
            f"/api/agents/{uuid4()}/executions?page=2&pageSize=10&status=completed"
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "page": 2,
        "pageSize": 10,
        "total": 21,
        "totalPages": 3,
    }


def test_execution_history_rejects_invalid_filters() -> None:
    async def override_session() -> AsyncIterator[PaginationSession]:
        yield PaginationSession()

    app.dependency_overrides[get_database_session] = override_session
    override_authenticated_user(PaginationSession.user_id)
    client = TestClient(app)
    try:
        response = client.get(
            f"/api/agents/{uuid4()}/executions?page=0&pageSize=100&status=unknown"
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 422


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
    user = cast(Any, SimpleNamespace(id=uuid4()))
    agent = SimpleNamespace(id=uuid4(), user_id=user.id)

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
                user,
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
