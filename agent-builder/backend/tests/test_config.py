import pytest
from pytest import MonkeyPatch

from app.config import Settings, get_settings


def test_settings_read_environment_and_mask_secrets(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@db/test")
    monkeypatch.setenv("REDIS_URL", "redis://cache:6379/1")
    monkeypatch.setenv("MISTRAL_API_KEY", "test-placeholder-key")
    monkeypatch.setenv("MISTRAL_MODEL", "test-model")
    monkeypatch.setenv("AUTH_SECRET", "test-auth-secret")
    monkeypatch.setenv("AUTH_COOKIE_SECURE", "true")
    monkeypatch.setenv("AUTH_SESSION_HOURS", "12")
    monkeypatch.setenv("RATE_LIMIT_REQUESTS", "25")
    monkeypatch.setenv("RATE_LIMIT_WINDOW_SECONDS", "45")
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.database_url == "postgresql+psycopg://user:pass@db/test"
    assert settings.redis_url == "redis://cache:6379/1"
    assert settings.mistral_api_key.get_secret_value() == "test-placeholder-key"
    assert settings.mistral_model == "test-model"
    assert settings.auth_secret.get_secret_value() == "test-auth-secret"
    assert settings.auth_cookie_secure is True
    assert settings.auth_session_hours == 12
    assert settings.rate_limit_requests == 25
    assert settings.rate_limit_window_seconds == 45
    assert "test-placeholder-key" not in repr(settings)
    assert "test-auth-secret" not in repr(settings)

    get_settings.cache_clear()


@pytest.mark.parametrize(
    ("database_url", "expected"),
    [
        (
            "postgres://user:password@database:5432/app",
            "postgresql+psycopg://user:password@database:5432/app",
        ),
        (
            "postgresql://user:password@database:5432/app",
            "postgresql+psycopg://user:password@database:5432/app",
        ),
        (
            "postgresql+psycopg://user:password@database:5432/app",
            "postgresql+psycopg://user:password@database:5432/app",
        ),
    ],
)
def test_settings_normalize_postgres_driver(
    monkeypatch: MonkeyPatch,
    database_url: str,
    expected: str,
) -> None:
    monkeypatch.setenv("DATABASE_URL", database_url)

    assert Settings().database_url == expected
