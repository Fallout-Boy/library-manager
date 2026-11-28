"""Unit tests: створення Book та validation (ЛР1 services)."""

import pytest

from book_catalog.exceptions import BookValidationError, DuplicateBookError, LibraryError
from book_catalog.models import Book
from book_catalog.services import MAX_YEAR, MIN_YEAR, add_book, validate_book


def make_book(**overrides: object) -> Book:
    data: dict[str, object] = {
        "isbn": "978-966-03-1510-5",
        "title": "Кобзар",
        "author": "Тарас Шевченко",
        "year": 2019,
        "pages": 704,
    }
    data.update(overrides)
    return Book(**data)  # type: ignore[arg-type]


def test_add_valid_book_normalizes_isbn() -> None:
    # Arrange
    books: list[Book] = []
    # Act
    add_book(books, make_book())
    # Assert
    assert len(books) == 1
    assert books[0].isbn == "9789660315105"


@pytest.mark.parametrize("year", [MIN_YEAR, MIN_YEAR + 1, MAX_YEAR - 1, MAX_YEAR])
def test_year_boundaries_are_accepted(year: int) -> None:
    validate_book(make_book(year=year))  # не піднімає exception


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("year", MIN_YEAR - 1, "Рік видання"),
        ("year", MAX_YEAR + 1, "Рік видання"),
        ("pages", 0, "сторінок"),
        ("pages", -5, "сторінок"),
        ("title", "   ", "Назва"),
        ("author", "", "Автор"),
        ("isbn", "12345", "ISBN"),
    ],
    ids=[
        "year-min-1",
        "year-max+1",
        "pages-zero",
        "pages-negative",
        "blank-title",
        "empty-author",
        "short-isbn",
    ],
)
def test_invalid_book_is_rejected(field: str, value: object, message: str) -> None:
    with pytest.raises(BookValidationError, match=message):
        validate_book(make_book(**{field: value}))


def test_minimum_pages_boundary() -> None:
    validate_book(make_book(pages=1))


def test_duplicate_isbn_raises_custom_exception() -> None:
    books: list[Book] = []
    add_book(books, make_book())

    with pytest.raises(DuplicateBookError) as exc_info:
        add_book(books, make_book(title="Інша назва"))

    assert isinstance(exc_info.value, LibraryError)  # ієрархія власних exceptions
    assert "9789660315105" in str(exc_info.value)
    assert len(books) == 1  # невдале додавання не змінило каталог
