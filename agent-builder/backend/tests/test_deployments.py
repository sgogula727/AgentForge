import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from pytest import MonkeyPatch
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deployments import (
    deactivate_deployment,
    invoke_deployment,
    list_agent_deployments,
)
from app.main import app
from app.providers import ModelProvider
from app.schemas import DeploymentInvokeRequest, DeploymentRead


def deployment_record(status: str = "active") -> SimpleNamespace:
    user_id = uuid4()
    return SimpleNamespace(
        id=uuid4(),
        agent_id=uuid4(),
        agent_version_id=uuid4(),
        agent_version=SimpleNamespace(version_number=3),
        agent=SimpleNamespace(user_id=user_id),
        deployment_key="dep_public_key",
        status=status,
        created_at=datetime.now(UTC),
    )


class DeploymentScalars:
    def __init__(self, deployments: list[SimpleNamespace]) -> None:
        self.deployments = deployments

    def all(self) -> list[SimpleNamespace]:
        return self.deployments


class DeploymentSession:
    def __init__(self, deployments: list[SimpleNamespace], user_id: object) -> None:
        self.deployments = deployments
        self.user_id = user_id
        self.commits = 0
        self.refreshes = 0

    async def get(self, model: object, identity: object) -> object:
        return SimpleNamespace(id=identity, user_id=self.user_id)

    async def scalar(self, statement: object) -> int:
        return 12

    async def scalars(self, statement: object) -> DeploymentScalars:
        return DeploymentScalars(self.deployments)

    async def commit(self) -> None:
        self.commits += 1

    async def refresh(self, instance: object) -> None:
        self.refreshes += 1


def test_deployment_routes_are_registered() -> None:
    paths = app.openapi()["paths"]

    assert "post" in paths["/api/agents/{agent_id}/deploy"]
    assert "post" in paths["/api/deployments/{deployment_key}/invoke"]
    assert "get" in paths["/api/deployments/{deployment_id}"]
    assert "get" in paths["/api/agents/{agent_id}/deployments"]
    assert "post" in paths["/api/deployments/{deployment_id}/deactivate"]


def test_deployment_schema_uses_camel_case() -> None:
    source = SimpleNamespace(
        id=uuid4(),
        agent_id=uuid4(),
        agent_version_id=uuid4(),
        version_number=2,
        deployment_key="dep_public_key",
        status="active",
        created_at=datetime.now(UTC),
    )

    deployment = DeploymentRead.model_validate(source)
    payload = deployment.model_dump(mode="json", by_alias=True)

    assert payload["agentId"] == str(source.agent_id)
    assert payload["versionNumber"] == 2
    assert payload["deploymentKey"] == "dep_public_key"


def test_deployment_invocation_requires_input() -> None:
    with pytest.raises(ValidationError):
        DeploymentInvokeRequest.model_validate({"input": ""})


def test_lists_paginated_deployments() -> None:
    item = deployment_record()
    user: Any = SimpleNamespace(id=item.agent.user_id)
    session = DeploymentSession([item], user.id)

    result = asyncio.run(
        list_agent_deployments(
            item.agent_id,
            cast(AsyncSession, session),
            user,
            page=2,
            page_size=10,
            deployment_status="active",
        )
    )

    assert result.total == 12
    assert result.total_pages == 2
    assert result.page == 2
    assert result.items[0].version_number == 3


def test_deactivates_deployment(monkeypatch: MonkeyPatch) -> None:
    deployment = deployment_record()
    user: Any = SimpleNamespace(id=deployment.agent.user_id)
    session = DeploymentSession([], user.id)

    async def fake_load(*args: Any, **kwargs: Any) -> Any:
        return deployment

    monkeypatch.setattr("app.api.deployments.load_deployment", fake_load)
    result = asyncio.run(
        deactivate_deployment(deployment.id, cast(AsyncSession, session), user)
    )

    assert result.status == "inactive"
    assert session.commits == 1
    assert session.refreshes == 1


def test_inactive_deployment_cannot_be_invoked(monkeypatch: MonkeyPatch) -> None:
    deployment = deployment_record(status="inactive")

    async def fake_load(*args: Any, **kwargs: Any) -> Any:
        return deployment

    monkeypatch.setattr("app.api.deployments.load_deployment", fake_load)
    with pytest.raises(HTTPException) as captured:
        asyncio.run(
            invoke_deployment(
                deployment.deployment_key,
                DeploymentInvokeRequest(input="Hello"),
                cast(AsyncSession, object()),
                cast(Redis, object()),
                cast(ModelProvider, object()),
                None,
            )
        )

    assert captured.value.status_code == 409
    assert captured.value.detail == "Deployment is not active"


def test_invokes_immutable_deployment(monkeypatch: MonkeyPatch) -> None:
    execution_id = uuid4()
    deployment = SimpleNamespace(
        id=uuid4(),
        status="active",
        agent=SimpleNamespace(id=uuid4()),
        agent_version=SimpleNamespace(workflow_json={"immutable": True}),
    )
    captured: dict[str, Any] = {}

    async def fake_load(*args: Any, **kwargs: Any) -> Any:
        return deployment

    async def fake_run(
        service: Any, agent: Any, input_value: str, **kwargs: Any
    ) -> Any:
        captured.update(kwargs)
        return SimpleNamespace(
            execution_id=execution_id,
            output=f"Deployed: {input_value}",
        )

    monkeypatch.setattr("app.api.deployments.load_deployment", fake_load)
    monkeypatch.setattr("app.api.deployments.ExecutionService.run", fake_run)

    result = asyncio.run(
        invoke_deployment(
            "dep_public_key",
            DeploymentInvokeRequest(input="Hello"),
            cast(AsyncSession, object()),
            cast(Redis, object()),
            cast(ModelProvider, object()),
            None,
        )
    )

    assert result.execution_id == execution_id
    assert result.output == "Deployed: Hello"
    assert captured["deployment_id"] == deployment.id
    assert captured["workflow_json"] == {"immutable": True}
