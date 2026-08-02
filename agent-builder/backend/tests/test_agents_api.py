from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from app.database import get_database_session
from app.main import app
from app.models import Agent, User


class ScalarAgents:
    def __init__(self, agents: list[Agent]) -> None:
        self.agents = agents

    def all(self) -> list[Agent]:
        return self.agents


class FakeSession:
    def __init__(self, agents: list[Agent] | None = None) -> None:
        self.agents = agents or []
        self.added: list[object] = []
        self.committed = False

    async def get(self, model: type[User], identity: UUID) -> User | None:
        return None

    def add(self, instance: object) -> None:
        self.added.append(instance)

    async def commit(self) -> None:
        self.committed = True

    async def refresh(self, agent: Agent) -> None:
        timestamp = datetime.now(UTC)
        agent.id = uuid4()
        agent.created_at = timestamp
        agent.updated_at = timestamp

    async def scalars(self, statement: object) -> ScalarAgents:
        return ScalarAgents(self.agents)


def test_create_agent_returns_persisted_agent() -> None:
    session = FakeSession()

    async def override_session() -> AsyncIterator[FakeSession]:
        yield session

    app.dependency_overrides[get_database_session] = override_session
    client = TestClient(app)
    user_id = uuid4()

    try:
        response = client.post(
            "/api/agents",
            json={
                "userId": str(user_id),
                "name": "Support agent",
                "description": "Answers support questions",
                "workflowJson": {"nodes": [], "edges": []},
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 201
    assert response.json()["userId"] == str(user_id)
    assert response.json()["name"] == "Support agent"
    assert response.json()["workflowJson"] == {"nodes": [], "edges": []}
    assert session.committed is True
    assert [type(instance) for instance in session.added] == [User, Agent]


def test_list_agents_returns_serialized_agents() -> None:
    timestamp = datetime.now(UTC)
    agent = Agent(
        id=uuid4(),
        user_id=uuid4(),
        name="Support agent",
        description=None,
        workflow_json={"nodes": [], "edges": []},
        status="draft",
        created_at=timestamp,
        updated_at=timestamp,
    )
    session = FakeSession([agent])

    async def override_session() -> AsyncIterator[FakeSession]:
        yield session

    app.dependency_overrides[get_database_session] = override_session
    client = TestClient(app)

    try:
        response = client.get("/api/agents")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": str(agent.id),
            "userId": str(agent.user_id),
            "name": "Support agent",
            "description": None,
            "workflowJson": {"nodes": [], "edges": []},
            "status": "draft",
            "createdAt": timestamp.isoformat().replace("+00:00", "Z"),
            "updatedAt": timestamp.isoformat().replace("+00:00", "Z"),
        }
    ]


def test_create_agent_rejects_invalid_payload() -> None:
    client = TestClient(app)
    payload: dict[str, Any] = {
        "userId": str(uuid4()),
        "name": "",
        "workflowJson": {"nodes": [], "edges": []},
    }

    response = client.post("/api/agents", json=payload)

    assert response.status_code == 422
