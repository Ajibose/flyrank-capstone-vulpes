"""Application settings, loaded from the environment and the repo-root .env."""

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# app/config.py -> app/ -> repo root
REPO_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: SecretStr
    vision_model: str
    embedding_model: str
    # SecretStr because these URLs can embed a password (user:pass@host).
    database_url: SecretStr
    redis_url: SecretStr


@lru_cache
def get_settings() -> Settings:
    return Settings()
