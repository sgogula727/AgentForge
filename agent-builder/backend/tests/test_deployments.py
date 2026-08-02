import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast
from uuid import uuid4

import pytest
from pydantic import ValidationError
from pytest import MonkeyPatch
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deployments import invoke_deployment
from app.main import app
from app.providers import ModelProvider
from app.schemas import DeploymentInvokeRequest, DeploymentRead


def test_deployment_routes_are_registered() -> None:
    paths = app.openapi()["paths"]

    assert "post" in paths["/api/agents/{agent_id}/deploy"]
    assert "post" in paths["/api/deployments/{deployment_key}/invoke"]
    assert "get" in paths["/api/deployments/{deployment_id}"]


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
