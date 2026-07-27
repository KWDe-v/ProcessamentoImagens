"""Typed application settings loaded from the environment / .env."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for Processamento de Imagens."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Processamento de Imagens"
    environment: str = "development"
    log_level: str = "INFO"
    log_json: bool = False


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
