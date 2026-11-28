"""Unit tests: value objects та entities (ЛР4)."""

from collections.abc import Callable

import pytest

from library_manager.domain.models import Book, BookCatalog, LibraryRegistry
from library_manager.domain.value_objects import ISBN, PublicationInfo


def test_isbn_normalizes_and_formats() -> None:
    isbn = ISBN("978-966-03-1510-5")
    assert isbn.value == "9789660315105"
    assert str(isbn) == "978-9-6603-1510-5"


@pytest.mark.parametrize("raw", ["9789660315100", "12345", "97896603151X5", ""])
def test_isbn_rejects_invalid_values(raw: str) -> None:
    with pytest.raises(ValueError, match="ISBN"):
        ISBN(raw)


@pytest.mark.parametrize(("year", "valid"), [(1449, False), (1450, True), (2026, True), (2027, False)])
def test_publication_year_boundaries(year: int, valid: bool) -> None:
    if valid:
        assert PublicationInfo(year).year == year
    else:
        with pytest.raises(ValueError, match="Publication year"):
            PublicationInfo(year)


def test_book_pages_setter_rejects_non_positive(make_domain_book: Callable[..., Book]) -> None:
    book = make_domain_book()
    with pytest.raises(ValueError, match="positive"):
        book.pages = 0
    assert book.pages == 704  # стан не змінився


def test_book_requires_title(make_domain_book: Callable[..., Book]) -> None:
    with pytest.raises(ValueError, match="title"):
        make_domain_book(title="   ")


def test_books_equal_by_isbn(make_domain_book: Callable[..., Book]) -> None:
    first = make_domain_book()
    second = make_domain_book(title="Кобзар (нове видання)", pages=800)
    assert first == second
    assert len({first, second}) == 1


def test_catalog_collection_protocol(make_domain_book: Callable[..., Book]) -> None:
    catalog = BookCatalog("Українська література")
    kobzar = make_domain_book()
    catalog.add(kobzar)

    assert len(catalog) == 1
    assert kobzar in catalog
    assert ISBN("9789660315105") in catalog
    assert catalog["978-966-03-1510-5"] is kobzar
    assert catalog.total_pages == 704
    with pytest.raises(ValueError, match="already"):
        catalog.add(make_domain_book())


def test_registry_counts_books_in_all_catalogs(make_domain_book: Callable[..., Book]) -> None:
    registry = LibraryRegistry("ЛНУ")
    registry.catalog("Поезія").add(make_domain_book())
    registry.catalog("Програмування").add(
        make_domain_book(isbn="9781492056355", title="Fluent Python", author="Luciano Ramalho")
    )
    assert len(registry) == 2
    assert {book.title for book in registry.all_books()} == {"Кобзар", "Fluent Python"}
