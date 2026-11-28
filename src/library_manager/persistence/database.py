"""Підключення до SQLite: engine, Session factory, declarative Base."""

import os
import sqlite3
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DEFAULT_DATABASE_URL = "sqlite:///library.db"


def get_database_url() -> str:
    """URL бази береться з environment variable, інакше — локальний файл."""
    return os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)


class Base(DeclarativeBase):
    """Базовий клас усіх ORM-моделей."""


def unicode_lower(value: str | None) -> str | None:
    """Вбудована lower() у SQLite змінює регістр лише ASCII-літер, а не кирилиці."""
    return value.lower() if value is not None else None


def configure_sqlite_connection(connection: sqlite3.Connection) -> None:
    connection.create_function("lower", 1, unicode_lower, deterministic=True)
    # SQLite за замовчуванням НЕ перевіряє FOREIGN KEY — вмикаємо для кожного з'єднання
    connection.execute("PRAGMA foreign_keys = ON")


def _on_connect(dbapi_connection: Any, _record: Any) -> None:
    if isinstance(dbapi_connection, sqlite3.Connection):
        configure_sqlite_connection(dbapi_connection)


def make_engine(url: str | None = None, *, echo: bool = False) -> Engine:
    url = url or get_database_url()
    # SQLite-з'єднання використовуються з різних потоків (FastAPI threadpool, ЛР8)
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, echo=echo, connect_args=connect_args)
    event.listen(engine, "connect", _on_connect)
    return engine


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)


def init_db(engine: Engine) -> None:
    """Створює таблиці за ORM-моделями (для tests і швидкого старту)."""
    from library_manager.persistence import models  # noqa: F401  (реєстрація моделей)

    Base.metadata.create_all(engine)
