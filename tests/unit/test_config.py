"""Configuration через environment variables (ЛР10)."""

from collections.abc import Iterator

import pytest
from pydantic import ValidationError

from book_catalog.config import Settings, get_settings
from book_catalog.persistence.database import get_database_url


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    for name in ("APP_ENV", "ENVIRONMENT", "DATABASE_URL", "LOG_LEVEL", "PORT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir("/")  # без локального .env
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()  # наступні tests не отримають налаштування цього test


def test_default_settings() -> None:
    settings = Settings()
    assert settings.environment == "development"
    assert settings.database_url == "sqlite:///library.db"
    assert settings.log_level == "INFO"


def test_settings_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DATABASE_URL", "sqlite:////app/data/books.db")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")

    settings = get_settings()

    assert (settings.environment, settings.log_level) == ("production", "DEBUG")
    assert get_database_url() == "sqlite:////app/data/books.db"


def test_environment_alias(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "test")
    assert Settings().environment == "test"


@pytest.mark.parametrize(("name", "value"), [("LOG_LEVEL", "LOUD"), ("APP_ENV", "staging"), ("PORT", "0")])
def test_invalid_configuration_fails_fast(monkeypatch: pytest.MonkeyPatch, name: str, value: str) -> None:
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError):
        Settings()
