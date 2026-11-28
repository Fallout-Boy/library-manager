"""Експеримент 4. Mock vs fake repository для LibraryService.add_book()."""

from unittest.mock import Mock

from library_manager.domain.dto import book_from_payload
from library_manager.domain.models import Book
from library_manager.domain.services import LibraryService

PAYLOAD = {"isbn": "9789660315105", "title": "Кобзар", "author": "Тарас Шевченко",
           "year": 2019, "pages": 704}


class FakeRepository:
    def __init__(self) -> None:
        self.items: dict[str, Book] = {}

    def add(self, item: Book) -> None:
        self.items[item.id] = item

    def get(self, item_id: str) -> Book | None:
        return self.items.get(item_id)

    def all(self) -> list[Book]:
        return list(self.items.values())

    def remove(self, item_id: str) -> bool:
        return self.items.pop(item_id, None) is not None


def test_add_book_with_mock() -> None:
    repository = Mock()
    repository.get.return_value = None  # потрібно знати, які методи викликає сервіс
    service = LibraryService(repository, Mock())
    book = book_from_payload(PAYLOAD)

    service.add_book(book)

    repository.get.assert_called_once_with("9789660315105")
    repository.add.assert_called_once_with(book)  # interaction testing


def test_add_book_with_fake() -> None:
    repository = FakeRepository()
    service = LibraryService(repository, Mock())

    service.add_book(book_from_payload(PAYLOAD))

    assert [b.title for b in service.search_by_author("шевченко")] == ["Кобзар"]  # state testing
