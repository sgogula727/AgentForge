from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = (
        "postgresql+psycopg://agent_builder:agent_builder@localhost:5432/agent_builder"
    )
    redis_url: str = "redis://localhost:6379/0"
    mistral_api_key: SecretStr = SecretStr("")
    mistral_model: str = ""
    auth_secret: SecretStr = SecretStr("development-auth-secret-change-me")
    auth_cookie_secure: bool = False
    auth_session_hours: int = Field(default=24, ge=1, le=720)
    rate_limit_requests: int = Field(default=30, ge=1, le=1000)
    rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)

    @field_validator("database_url")
    @classmethod
    def use_async_postgres_driver(cls, value: str) -> str:
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg://", 1)
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
