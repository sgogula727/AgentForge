from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from app.auth import get_current_user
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
        self.deleted: Agent | None = None

    async def get(self, model: type[Any], identity: UUID) -> Any | None:
        if model is Agent:
            return next((agent for agent in self.agents if agent.id == identity), None)
        return None

    def add(self, instance: object) -> None:
        self.added.append(instance)

    async def commit(self) -> None:
        self.committed = True

    async def refresh(self, agent: Agent) -> None:
        timestamp = datetime.now(UTC)
        if agent.id is None:
            agent.id = uuid4()
        if agent.created_at is None:
            agent.created_at = timestamp
        agent.updated_at = timestamp

    async def scalars(self, statement: object) -> ScalarAgents:
        return ScalarAgents(self.agents)

    async def delete(self, agent: Agent) -> None:
        self.deleted = agent


def make_agent() -> Agent:
    timestamp = datetime.now(UTC)
    return Agent(
        id=uuid4(),
        user_id=uuid4(),
        name="Support agent",
        description=None,
        workflow_json={"nodes": [], "edges": []},
        status="draft",
        created_at=timestamp,
        updated_at=timestamp,
    )


def override_database_session(session: FakeSession, user: User | None = None) -> User:
    current_user = user or User(
        id=session.agents[0].user_id if session.agents else uuid4(),
        email="owner@example.com",
        created_at=datetime.now(UTC),
    )

    async def override_session() -> AsyncIterator[FakeSession]:
        yield session

    async def override_user() -> User:
        return current_user

    app.dependency_overrides[get_database_session] = override_session
    app.dependency_overrides[get_current_user] = override_user
    return current_user


def test_create_agent_returns_persisted_agent() -> None:
    session = FakeSession()

    user = override_database_session(session)
    client = TestClient(app)

    try:
        response = client.post(
            "/api/agents",
            json={
                "name": "Support agent",
                "description": "Answers support questions",
                "workflowJson": {"nodes": [], "edges": []},
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 201
    assert response.json()["userId"] == str(user.id)
    assert response.json()["name"] == "Support agent"
    assert response.json()["workflowJson"] == {"nodes": [], "edges": []}
    assert session.committed is True
    assert [type(instance) for instance in session.added] == [Agent]


def test_list_agents_returns_serialized_agents() -> None:
    agent = make_agent()
    session = FakeSession([agent])
    override_database_session(session)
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
            "createdAt": agent.created_at.isoformat().replace("+00:00", "Z"),
            "updatedAt": agent.updated_at.isoformat().replace("+00:00", "Z"),
        }
    ]


def test_create_agent_rejects_invalid_payload() -> None:
    override_database_session(FakeSession())
    client = TestClient(app)
    payload: dict[str, Any] = {
        "name": "",
        "workflowJson": {"nodes": [], "edges": []},
    }

    try:
        response = client.post("/api/agents", json=payload)
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 422


def test_get_agent_returns_agent() -> None:
    agent = make_agent()
    override_database_session(FakeSession([agent]))
    client = TestClient(app)

    try:
        response = client.get(f"/api/agents/{agent.id}")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["id"] == str(agent.id)


def test_update_agent_persists_provided_fields() -> None:
    agent = make_agent()
    session = FakeSession([agent])
    override_database_session(session)
    client = TestClient(app)

    try:
        response = client.put(
            f"/api/agents/{agent.id}",
            json={
                "name": "Updated agent",
                "workflowJson": {"nodes": [{"id": "input-1"}], "edges": []},
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["name"] == "Updated agent"
    assert agent.workflow_json == {"nodes": [{"id": "input-1"}], "edges": []}
    assert session.committed is True


def test_delete_agent_returns_no_content() -> None:
    agent = make_agent()
    session = FakeSession([agent])
    override_database_session(session)
    client = TestClient(app)

    try:
        response = client.delete(f"/api/agents/{agent.id}")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 204
    assert response.content == b""
    assert session.deleted is agent
    assert session.committed is True


def test_agent_routes_return_not_found() -> None:
    agent_id = uuid4()
    session = FakeSession()
    override_database_session(session)
    client = TestClient(app)

    try:
        get_response = client.get(f"/api/agents/{agent_id}")
        update_response = client.put(
            f"/api/agents/{agent_id}", json={"name": "Updated agent"}
        )
        delete_response = client.delete(f"/api/agents/{agent_id}")
    finally:
        app.dependency_overrides.clear()

    assert get_response.status_code == 404
    assert update_response.status_code == 404
    assert delete_response.status_code == 404
    assert get_response.json() == {"detail": "Agent not found"}


def test_agent_is_hidden_from_another_user() -> None:
    agent = make_agent()
    other_user = User(
        id=uuid4(),
        email="other@example.com",
        created_at=datetime.now(UTC),
    )
    override_database_session(FakeSession([agent]), other_user)
    client = TestClient(app)
    try:
        response = client.get(f"/api/agents/{agent.id}")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404
    assert response.json() == {"detail": "Agent not found"}
