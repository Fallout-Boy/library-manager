"""Integration tests: SQLite + SQLAlchemy repositories, транзакції, міграції (ЛР7)."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from library_manager.persistence.database import init_db, make_engine, make_session_factory
from library_manager.persistence.dbapi import find_books_by_author
from library_manager.persistence.repositories import AuthorRepository, BookRepository
from library_manager.persistence.services import CatalogService, NewBook, PersistenceError

pytestmark = pytest.mark.integration
PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "test_library.db"  # окрема тестова база для кожного test


@pytest.fixture
def engine(db_path: Path) -> Iterator[Engine]:
    engine = make_engine(f"sqlite:///{db_path}")
    init_db(engine)
    yield engine
    engine.dispose()  # teardown: закрити всі з'єднання


@pytest.fixture
def sessions(engine: Engine) -> sessionmaker[Session]:
    return make_session_factory(engine)


@pytest.fixture
def service(sessions: sessionmaker[Session]) -> CatalogService:
    return CatalogService(sessions)


@pytest.fixture
def seeded(service: CatalogService) -> CatalogService:
    service.add_author_with_books("Тарас Шевченко", [NewBook("Кобзар", 2019, 704, "9789660315105")])
    service.add_author_with_books("Іван Франко", [
        NewBook("Захар Беркут", 2018, 224), NewBook("Лис Микита", 2016, 176)])
    service.add_book("Luciano Ramalho", NewBook("Fluent Python", 2022, 1012))
    return service


def test_author_crud(sessions: sessionmaker[Session]) -> None:
    with sessions() as session:
        authors = AuthorRepository(session)
        created = authors.add("  Леся Українка ")
        session.commit()
        assert created.id is not None and created.name == "Леся Українка"

        assert authors.update(created.id, "Лариса Косач")
        session.commit()
        assert authors.get(created.id).name == "Лариса Косач"  # type: ignore[union-attr]

        assert authors.delete(created.id) is True
        session.commit()
        assert authors.get(created.id) is None
        assert authors.delete(created.id) is False


def test_book_crud(sessions: sessionmaker[Session]) -> None:
    with sessions() as session:
        author = AuthorRepository(session).add("Тарас Шевченко")
        books = BookRepository(session)
        book = books.add(title="Кобзар", author_id=author.id, year=2019, pages=704)
        session.commit()

        assert books.get(book.id).title == "Кобзар"  # type: ignore[union-attr]
        books.update(book.id, pages=710)
        session.commit()
        assert books.get(book.id).pages == 710  # type: ignore[union-attr]
        with pytest.raises(ValueError, match="Unknown"):
            books.update(book.id, colour="red")
        assert books.delete(book.id) is True
        session.commit()
        assert books.count() == 0


def test_author_books_relationship_and_cascade(seeded: CatalogService,
                                               sessions: sessionmaker[Session]) -> None:
    with sessions() as session:
        franko = AuthorRepository(session).get_by_name("Іван Франко")
        assert franko is not None
        assert [book.title for book in franko.books] == ["Лис Микита", "Захар Беркут"]  # order_by year
        franko_id = franko.id

    assert seeded.delete_author(franko_id) is True
    with sessions() as session:
        assert BookRepository(session).search_by_author("франко") == []


def test_queries_filter_largest_average(seeded: CatalogService, sessions: sessionmaker[Session]) -> None:
    with sessions() as session:
        books = BookRepository(session)
        assert [b.title for b in books.filter_by_year(2017, 2019)] == ["Захар Беркут", "Кобзар"]
        assert books.largest_book().title == "Fluent Python"  # type: ignore[union-attr]
        assert books.average_pages() == pytest.approx((704 + 224 + 176 + 1012) / 4)
        assert [b.title for b in books.search_by_author("ФРАНКО")] == ["Лис Микита", "Захар Беркут"]
        stats = {s.author: s for s in books.author_statistics()}
        assert stats["Іван Франко"].books == 2
        assert stats["Іван Франко"].average_pages == pytest.approx(200.0)


def test_empty_database_statistics(sessions: sessionmaker[Session]) -> None:
    with sessions() as session:
        books = BookRepository(session)
        assert books.largest_book() is None
        assert books.average_pages() == 0.0
        assert books.list_all() == []


def test_transaction_rollback_keeps_database_unchanged(seeded: CatalogService,
                                                       sessions: sessionmaker[Session]) -> None:
    with pytest.raises(PersistenceError) as exc_info:
        seeded.add_author_with_books("Леся Українка", [
            NewBook("Лісова пісня", 2021, 192), NewBook("Бракована книга", 2021, 0)])

    assert isinstance(exc_info.value.__cause__, IntegrityError)
    with sessions() as session:
        assert AuthorRepository(session).get_by_name("Леся Українка") is None
        assert BookRepository(session).count() == 4


def test_rollback_on_empty_title(seeded: CatalogService, sessions: sessionmaker[Session]) -> None:
    with pytest.raises(PersistenceError):
        seeded.add_author_with_books("Ліна Костенко", [NewBook("   ", 2010, 100)])
    with sessions() as session:
        assert AuthorRepository(session).get_by_name("Ліна Костенко") is None


@pytest.mark.parametrize(("year", "pages"), [(1449, 100), (2027, 100), (2020, 0), (2020, -1)])
def test_check_constraints(sessions: sessionmaker[Session], year: int, pages: int) -> None:
    with sessions() as session:
        author = AuthorRepository(session).add("Автор")
        with pytest.raises(IntegrityError):
            BookRepository(session).add(title="T", author_id=author.id, year=year, pages=pages)
        session.rollback()


def test_unique_isbn_and_foreign_key(seeded: CatalogService, sessions: sessionmaker[Session]) -> None:
    with pytest.raises(PersistenceError):
        seeded.add_book("Тарас Шевченко", NewBook("Дублікат", 2020, 10, "9789660315105"))
    with sessions() as session:
        with pytest.raises(IntegrityError):  # FOREIGN KEY увімкнено через PRAGMA
            BookRepository(session).add(title="Сирота", author_id=999, year=2020, pages=10)


def test_dbapi_parameterized_search(seeded: CatalogService, db_path: Path) -> None:
    rows = find_books_by_author(db_path, "франко")
    assert rows == [("Лис Микита", "Іван Франко", 2016, 176), ("Захар Беркут", "Іван Франко", 2018, 224)]
    assert find_books_by_author(db_path, "' OR '1'='1") == []  # SQL injection не спрацьовує


def test_migrations_upgrade_and_downgrade(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    url = f"sqlite:///{tmp_path / 'migrated.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config(str(PROJECT_ROOT / "alembic.ini"))

    def book_columns() -> set[str]:
        engine = make_engine(url)
        try:
            return {column["name"] for column in inspect(engine).get_columns("books")}
        finally:
            engine.dispose()

    command.upgrade(config, "head")
    assert "isbn" in book_columns()

    command.downgrade(config, "0001")
    assert "isbn" not in book_columns()
