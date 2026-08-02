from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.auth import create_session, read_session
from app.config import Settings, get_settings
from app.database import get_database_session
from app.main import app
from app.models import User


class AuthSession:
    def __init__(self) -> None:
        self.user: User | None = None

    async def scalar(self, statement: object) -> User | None:
        return self.user

    async def get(self, model: object, identity: UUID) -> User | None:
        if self.user is not None and self.user.id == identity:
            return self.user
        return None

    def add(self, user: User) -> None:
        self.user = user

    async def commit(self) -> None:
        return None

    async def refresh(self, user: User) -> None:
        if user.id is None:
            user.id = uuid4()
        if user.created_at is None:
            user.created_at = datetime.now(UTC)

    async def scalars(self, statement: object) -> object:
        raise AssertionError("Agent listing must not run without authentication")


def test_session_signature_rejects_tampering() -> None:
    settings = Settings(auth_secret=SecretStr("test-secret"))
    user_id = uuid4()
    session = create_session(user_id, settings)

    assert read_session(session, settings) == user_id
    assert read_session(f"{session}x", settings) is None


def test_login_sets_http_only_cookie_and_returns_current_user() -> None:
    session = AuthSession()
    settings = Settings(auth_secret=SecretStr("test-secret"))

    async def override_session() -> AsyncIterator[AuthSession]:
        yield session

    app.dependency_overrides[get_database_session] = override_session
    app.dependency_overrides[get_settings] = lambda: settings
    client = TestClient(app)
    try:
        login = client.post("/api/auth/login", json={"email": "Owner@Example.com"})
        current = client.get("/api/auth/me")
    finally:
        app.dependency_overrides.clear()

    assert login.status_code == 200
    assert login.json()["email"] == "owner@example.com"
    assert "HttpOnly" in login.headers["set-cookie"]
    assert "SameSite=lax" in login.headers["set-cookie"]
    assert current.status_code == 200
    assert current.json()["id"] == login.json()["id"]


def test_agent_listing_requires_authentication() -> None:
    session = AuthSession()

    async def override_session() -> AsyncIterator[AuthSession]:
        yield session

    app.dependency_overrides[get_database_session] = override_session
    client = TestClient(app)
    try:
        response = client.get("/api/agents")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 401
    assert response.json() == {"detail": "Authentication required"}
