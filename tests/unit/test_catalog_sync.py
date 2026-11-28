"""Unit tests: async зовнішній каталог через AsyncMock."""

from collections.abc import Callable
from unittest.mock import AsyncMock, Mock

import pytest

from library_manager.domain.catalog_sync import CatalogSyncService, CatalogUnavailableError
from library_manager.domain.dto import BookPayload
from library_manager.domain.services import LibraryService


async def test_sync_author_imports_new_books(library: LibraryService, notifier: Mock,
                                             make_payload: Callable[..., BookPayload]) -> None:
    catalog = AsyncMock()
    catalog.fetch_books.return_value = [
        make_payload(),
        make_payload(isbn="9789660394322", title="Тіні забутих предків", pages=160),
    ]
    service = CatalogSyncService(catalog, library)

    added = await service.sync_author("Тарас Шевченко")

    assert added == 2
    catalog.fetch_books.assert_awaited_once_with("Тарас Шевченко")
    assert notifier.notify.call_count == 2


async def test_sync_skips_duplicates(library: LibraryService,
                                     make_payload: Callable[..., BookPayload]) -> None:
    catalog = AsyncMock()
    catalog.fetch_books.return_value = [make_payload(), make_payload()]

    assert await CatalogSyncService(catalog, library).sync_author("Шевченко") == 1


async def test_catalog_timeout_is_chained(library: LibraryService, notifier: Mock) -> None:
    catalog = AsyncMock()
    catalog.fetch_books.side_effect = TimeoutError("no response in 5 s")

    with pytest.raises(CatalogUnavailableError) as exc_info:
        await CatalogSyncService(catalog, library).sync_author("Франко")

    assert isinstance(exc_info.value.__cause__, TimeoutError)  # exception chaining
    notifier.notify.assert_not_called()


async def test_invalid_external_payload_is_skipped(library: LibraryService,
                                                   make_payload: Callable[..., BookPayload]) -> None:
    catalog = AsyncMock()
    catalog.fetch_books.return_value = [
        make_payload(isbn="9789660315100"),  # неправильна контрольна цифра ISBN
        make_payload(isbn="9789660394322", title="Тіні забутих предків", pages=160),
    ]

    added = await CatalogSyncService(catalog, library).sync_author("Коцюбинський")

    assert added == 1
    assert [book.title for book in library.search_by_title("тіні")] == ["Тіні забутих предків"]
