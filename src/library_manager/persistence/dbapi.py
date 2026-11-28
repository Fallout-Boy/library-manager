"""Прямий доступ через Python DB-API (модуль sqlite3)."""

import sqlite3
from contextlib import closing
from pathlib import Path

from library_manager.persistence.database import configure_sqlite_connection

FIND_BY_AUTHOR_SQL = """
SELECT books.title, authors.name, books.year, books.pages
FROM books
JOIN authors ON authors.id = books.author_id
WHERE lower(authors.name) LIKE ?
ORDER BY books.year
"""


def sqlite_path(database_url: str) -> Path:
    """sqlite:///library.db → Path('library.db')."""
    prefix = "sqlite:///"
    if not database_url.startswith(prefix):
        raise ValueError(f"Not a SQLite URL: {database_url}")
    return Path(database_url.removeprefix(prefix))


def find_books_by_author(db_path: Path, author: str) -> list[tuple[str, str, int, int]]:
    """Parameterized query: значення передається окремо від SQL (захист від SQL injection)."""
    with closing(sqlite3.connect(db_path)) as connection:
        configure_sqlite_connection(connection)  # Unicode-aware lower()
        cursor = connection.execute(FIND_BY_AUTHOR_SQL, (f"%{author.strip().lower()}%",))
        return [tuple(row) for row in cursor.fetchall()]
