"""Конфігурація застосунку через environment variables (pydantic-settings).

Значення читаються з оточення або з файлу .env (у Git не потрапляє, див. .env.example).
Secrets у коді не зберігаються: усе, що залежить від середовища, передається ззовні.
"""

import logging
from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from book_catalog import __version__


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Book Catalog"
    environment: Literal["development", "test", "production"] = Field(
        default="development", validation_alias=AliasChoices("APP_ENV", "ENVIRONMENT")
    )
    database_url: str = "sqlite:///library.db"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)

    @property
    def version(self) -> str:
        return __version__


@lru_cache
def get_settings() -> Settings:
    """Один об'єкт Settings на процес (після зміни оточення — get_settings.cache_clear())."""
    return Settings()


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
