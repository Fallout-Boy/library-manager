"""Власні iterable та iterator classes."""

from collections.abc import Iterator

from library_manager.streaming.models import BookRecord


class BookShelf:
    """Iterable: полиця з книгами, яку можна обходити багато разів."""

    def __init__(self, books: list[BookRecord]) -> None:
        self._books = list(books)

    def __iter__(self) -> "ShelfIterator":
        # Кожен виклик iter() створює НОВИЙ iterator зі своїм станом.
        return ShelfIterator(self._books)

    def __len__(self) -> int:
        return len(self._books)


class ShelfIterator:
    """Iterator: зберігає поточну позицію обходу полиці."""

    def __init__(self, books: list[BookRecord]) -> None:
        self._books = books
        self._position = 0

    def __iter__(self) -> "ShelfIterator":
        return self

    def __next__(self) -> BookRecord:
        if self._position >= len(self._books):
            raise StopIteration
        book = self._books[self._position]
        self._position += 1
        return book


class PageCountdown:
    """Iterator, що повертає номери сторінок від last до 1 (зворотний відлік)."""

    def __init__(self, last: int) -> None:
        self.current = last

    def __iter__(self) -> Iterator[int]:
        return self

    def __next__(self) -> int:
        if self.current <= 0:
            raise StopIteration
        value = self.current
        self.current -= 1
        return value
