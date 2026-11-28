"""Caching статистики автора з cache invalidation (ЛР9)."""

from __future__ import annotations

from collections.abc import Iterable
from functools import _CacheInfo, lru_cache

from library_manager.models import Book
from library_manager.performance.analytics import (
    AuthorStats,
    normalize_author,
    page_statistics_python,
)


class CachedBookCatalog:
    """In-memory каталог, у якому повторна статистика автора береться з кешу.

    Cache key = (нормалізований автор, version). Будь-яка зміна каталогу збільшує version,
    тому старі записи більше не можуть бути повернені (invalidation), а cache_clear()
    звільняє пам'ять, яку вони займали.
    """

    def __init__(self, books: Iterable[Book] = (), maxsize: int = 256) -> None:
        self._books: list[Book] = list(books)
        self._version = 0
        self._cached = lru_cache(maxsize=maxsize)(self._compute_author_statistics)

    @property
    def version(self) -> int:
        return self._version

    def __len__(self) -> int:
        return len(self._books)

    # --------- зміни каталогу => invalidation ---------
    def _invalidate(self) -> None:
        self._version += 1
        self._cached.cache_clear()

    def add_book(self, book: Book) -> None:
        self._books.append(book)
        self._invalidate()

    def update_pages(self, isbn: str, pages: int) -> None:
        for book in self._books:
            if book.isbn == isbn:
                book.pages = pages
                self._invalidate()
                return
        raise KeyError(isbn)

    # --------- статистика ---------
    def author_statistics(self, author: str) -> AuthorStats | None:
        return self._cached(normalize_author(author), self._version)

    def author_statistics_uncached(self, author: str) -> AuthorStats | None:
        return self._compute_author_statistics(normalize_author(author), self._version)

    def cache_info(self) -> _CacheInfo:
        return self._cached.cache_info()

    def _compute_author_statistics(self, key: str, version: int) -> AuthorStats | None:
        """Дорога операція: повний прохід каталогом (version — частина cache key)."""
        pages = [book.pages for book in self._books if normalize_author(book.author) == key]
        if not pages:
            return None
        stats = page_statistics_python(pages)
        return AuthorStats(key, stats.count, sum(pages), stats.average, stats.minimum, stats.maximum,
                           stats.std)
