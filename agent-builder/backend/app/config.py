from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = (
        "postgresql+psycopg://agent_builder:agent_builder@localhost:5432/agent_builder"
    )
    redis_url: str = "redis://localhost:6379/0"
    mistral_api_key: SecretStr = SecretStr("")
    mistral_model: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
