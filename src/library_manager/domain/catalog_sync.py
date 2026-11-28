"""Асинхронна синхронізація з зовнішнім каталогом книг."""

from typing import Protocol

from library_manager.domain.dto import BookPayload, book_from_payload
from library_manager.domain.services import LibraryService
from library_manager.exceptions import DuplicateBookError, LibraryError


class CatalogUnavailableError(LibraryError):
    """Зовнішній каталог не відповів або повернув помилку."""


class ExternalCatalog(Protocol):
    """Зовнішнє джерело книг (наприклад, HTTP API іншої бібліотеки)."""

    async def fetch_books(self, author: str) -> list[BookPayload]: ...


class CatalogSyncService:
    """Імпортує книги автора із зовнішнього каталогу в LibraryService."""

    def __init__(self, catalog: ExternalCatalog, library: LibraryService) -> None:
        self._catalog = catalog
        self._library = library

    async def sync_author(self, author: str) -> int:
        """Повертає кількість нових книг; дублікати та некоректні записи пропускаються."""
        try:
            payloads = await self._catalog.fetch_books(author)
        except (TimeoutError, ConnectionError) as error:
            raise CatalogUnavailableError(f"Каталог недоступний для автора {author!r}") from error

        added = 0
        for payload in payloads:
            try:
                self._library.add_book(book_from_payload(payload))
            except (DuplicateBookError, ValueError, KeyError):
                continue
            added += 1
        return added
