from pytest import MonkeyPatch

from app.config import get_settings


def test_settings_read_environment_and_mask_secrets(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@db/test")
    monkeypatch.setenv("REDIS_URL", "redis://cache:6379/1")
    monkeypatch.setenv("MISTRAL_API_KEY", "test-placeholder-key")
    monkeypatch.setenv("MISTRAL_MODEL", "test-model")
    monkeypatch.setenv("RATE_LIMIT_REQUESTS", "25")
    monkeypatch.setenv("RATE_LIMIT_WINDOW_SECONDS", "45")
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.database_url == "postgresql+psycopg://user:pass@db/test"
    assert settings.redis_url == "redis://cache:6379/1"
    assert settings.mistral_api_key.get_secret_value() == "test-placeholder-key"
    assert settings.mistral_model == "test-model"
    assert settings.rate_limit_requests == 25
    assert settings.rate_limit_window_seconds == 45
    assert "test-placeholder-key" not in repr(settings)

    get_settings.cache_clear()
