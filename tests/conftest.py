"""Спільні fixtures test suite."""

import logging
from collections.abc import Callable, Iterator
from pathlib import Path
from unittest.mock import Mock

import pytest

from library_manager.domain.dto import BookPayload, book_from_payload
from library_manager.domain.models import Book as DomainBook
from library_manager.domain.repositories import InMemoryRepository
from library_manager.domain.services import LibraryService
from library_manager.models import Book

CSV_HEADER = "isbn,title,author,year,pages\n"


@pytest.fixture
def sample_books() -> list[Book]:
    """Невеликий каталог ЛР1 (новий list для кожного test — без shared state)."""
    return [
        Book("9789660315105", "Кобзар", "Тарас Шевченко", 2019, 704),
        Book("9789660145726", "Лісова пісня", "Леся Українка", 2021, 192),
        Book("9786175850237", "Захар Беркут", "Іван Франко", 2018, 224),
        Book("9789660394322", "Тіні забутих предків", "Михайло Коцюбинський", 2020, 160),
        Book("9781492056355", "Fluent Python", "Luciano Ramalho", 2022, 1012),
    ]


@pytest.fixture
def make_payload() -> Callable[..., BookPayload]:
    """Fixture factory: створює коректний BookPayload із перевизначенням полів."""

    def factory(**overrides: object) -> BookPayload:
        payload: BookPayload = {
            "isbn": "9789660315105",
            "title": "Кобзар",
            "author": "Тарас Шевченко",
            "year": 2019,
            "pages": 704,
        }
        payload.update(overrides)  # type: ignore[typeddict-item]
        return payload

    return factory


@pytest.fixture
def make_domain_book(make_payload: Callable[..., BookPayload]) -> Callable[..., DomainBook]:
    """Fixture factory для domain Book (ЛР4)."""

    def factory(**overrides: object) -> DomainBook:
        return book_from_payload(make_payload(**overrides))

    return factory


@pytest.fixture
def repository() -> InMemoryRepository[DomainBook]:
    return InMemoryRepository[DomainBook]()


@pytest.fixture
def notifier() -> Mock:
    return Mock(spec=["notify"])


@pytest.fixture
def library(repository: InMemoryRepository[DomainBook], notifier: Mock) -> LibraryService:
    return LibraryService(repository=repository, notifier=notifier)


@pytest.fixture
def write_csv(tmp_path: Path) -> Callable[[str, str], Path]:
    """Fixture factory: записує CSV у тимчасовий каталог test."""

    def factory(rows: str, name: str = "books.csv") -> Path:
        path = tmp_path / name
        path.write_text(CSV_HEADER + rows, encoding="utf-8")
        return path

    return factory


@pytest.fixture
def isolated_logging() -> Iterator[None]:
    """Fixture із yield: після test повертає root logger у початковий стан."""
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    yield
    for handler in root.handlers[:]:
        if handler not in handlers:
            handler.close()
            root.removeHandler(handler)
    root.setLevel(level)


class FakeBookRepository(InMemoryRepository[DomainBook]):
    """Fake repository: справжня поведінка зберігання + лічильник викликів add()."""

    def __init__(self) -> None:
        super().__init__()
        self.add_calls = 0

    def add(self, item: DomainBook) -> None:
        self.add_calls += 1
        super().add(item)


@pytest.fixture
def fake_repository() -> FakeBookRepository:
    return FakeBookRepository()
