import asyncio
import json
from typing import Any, cast
from uuid import uuid4

import pytest
from redis.asyncio import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Agent, Execution, ExecutionStep
from app.providers import ModelProvider, ProviderResult, ProviderTimeoutError
from app.services import ExecutionRunFailed, ExecutionService, TemporaryStateUnavailable


class FakeSession:
    def __init__(self) -> None:
        self.added: list[object] = []
        self.commits = 0

    def add(self, instance: object) -> None:
        self.added.append(instance)

    def add_all(self, instances: list[object]) -> None:
        self.added.extend(instances)

    async def commit(self) -> None:
        self.commits += 1


class FakeRedis:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.values: list[tuple[str, str, int | None]] = []

    async def set(
        self,
        name: str,
        value: str,
        ex: int | None = None,
    ) -> bool:
        if self.error is not None:
            raise self.error
        self.values.append((name, value, ex))
        return True


class ExecutionProvider(ModelProvider):
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error

    async def generate(
        self,
        messages: list[dict[str, str]],
        config: dict[str, Any],
    ) -> ProviderResult:
        if self.error is not None:
            raise self.error
        return {
            "content": "Stored answer",
            "model": "stored-model",
            "latency_ms": 10,
            "usage": {
                "input_tokens": 5,
                "output_tokens": 3,
                "total_tokens": 8,
            },
            "finish_reason": "stop",
        }


def workflow() -> dict[str, Any]:
    return {
        "nodes": [
            {
                "id": "input-1",
                "type": "input",
                "position": {"x": 0, "y": 0},
                "config": {"variableName": "message"},
            },
            {
                "id": "prompt-1",
                "type": "prompt",
                "position": {"x": 200, "y": 0},
                "config": {
                    "promptTemplate": "Question: {message}",
                    "templateVariables": ["message"],
                },
            },
            {
                "id": "llm-1",
                "type": "llm",
                "position": {"x": 400, "y": 0},
                "config": {"model": "configured-model"},
            },
            {
                "id": "output-1",
                "type": "output",
                "position": {"x": 600, "y": 0},
                "config": {},
            },
        ],
        "edges": [
            {"id": "edge-1", "source": "input-1", "target": "prompt-1"},
            {"id": "edge-2", "source": "prompt-1", "target": "llm-1"},
            {"id": "edge-3", "source": "llm-1", "target": "output-1"},
        ],
    }


def make_agent() -> Agent:
    return Agent(
        id=uuid4(),
        user_id=uuid4(),
        name="Runnable agent",
        description=None,
        workflow_json=workflow(),
        status="draft",
    )


def make_service(
    session: FakeSession,
    redis: FakeRedis,
    provider: ModelProvider,
) -> ExecutionService:
    return ExecutionService(
        cast(AsyncSession, session),
        cast(Redis, redis),
        provider,
    )


def test_persists_successful_execution_and_steps() -> None:
    session = FakeSession()
    redis = FakeRedis()
    service = make_service(session, redis, ExecutionProvider())

    response = asyncio.run(service.run(make_agent(), "Hello"))

    execution = next(item for item in session.added if isinstance(item, Execution))
    steps = [item for item in session.added if isinstance(item, ExecutionStep)]
    assert execution.status == "completed"
    assert execution.input_json == {"input": "Hello"}
    assert execution.output_json == {"output": "Stored answer"}
    assert execution.model_name == "stored-model"
    assert execution.total_tokens == 8
    assert len(steps) == 4
    assert [step.status for step in steps] == ["completed"] * 4
    assert session.commits == 2
    assert response.execution_id == execution.id
    assert response.output == "Stored answer"
    assert [json.loads(value)["status"] for _, value, _ in redis.values] == [
        "running",
        "completed",
    ]
    assert all(expiration == 3600 for _, _, expiration in redis.values)


def test_runs_immutable_deployment_workflow() -> None:
    session = FakeSession()
    redis = FakeRedis()
    service = make_service(session, redis, ExecutionProvider())
    agent = make_agent()
    agent.workflow_json = {"nodes": [], "edges": []}
    deployment_id = uuid4()

    response = asyncio.run(
        service.run(
            agent,
            "Hello",
            deployment_id=deployment_id,
            workflow_json=workflow(),
        )
    )

    execution = next(item for item in session.added if isinstance(item, Execution))
    assert response.output == "Stored answer"
    assert execution.deployment_id == deployment_id


def test_persists_failed_execution_and_steps() -> None:
    session = FakeSession()
    redis = FakeRedis()
    provider = ExecutionProvider(ProviderTimeoutError("Mistral request timed out"))
    service = make_service(session, redis, provider)

    with pytest.raises(ExecutionRunFailed) as captured:
        asyncio.run(service.run(make_agent(), "Hello"))

    execution = next(item for item in session.added if isinstance(item, Execution))
    steps = [item for item in session.added if isinstance(item, ExecutionStep)]
    assert captured.value.execution_id == execution.id
    assert execution.status == "failed"
    assert execution.error_message == "Mistral request timed out"
    assert steps[-1].node_type == "llm"
    assert steps[-1].status == "failed"
    assert [json.loads(value)["status"] for _, value, _ in redis.values] == [
        "running",
        "failed",
    ]


def test_persists_workflow_validation_failure() -> None:
    session = FakeSession()
    redis = FakeRedis()
    service = make_service(session, redis, ExecutionProvider())
    agent = make_agent()
    agent.workflow_json["nodes"][2]["config"]["model"] = ""

    with pytest.raises(ExecutionRunFailed, match="at least 1 character") as captured:
        asyncio.run(service.run(agent, "Hello"))

    execution = next(item for item in session.added if isinstance(item, Execution))
    steps = [item for item in session.added if isinstance(item, ExecutionStep)]
    assert captured.value.execution_id == execution.id
    assert execution.status == "failed"
    assert execution.completed_at is not None
    assert execution.error_message == "String should have at least 1 character"
    assert steps == []
    assert [json.loads(value)["status"] for _, value, _ in redis.values] == [
        "running",
        "failed",
    ]


def test_requires_redis_before_persisting_or_running() -> None:
    session = FakeSession()
    redis = FakeRedis(RedisConnectionError("unavailable"))
    service = make_service(session, redis, ExecutionProvider())

    with pytest.raises(TemporaryStateUnavailable, match="Redis is required"):
        asyncio.run(service.run(make_agent(), "Hello"))

    assert session.added == []
    assert session.commits == 0
