"""Unit tests: пошук, фільтрація, статистика каталогу (ЛР1)."""

import pytest

from library_manager.models import Book
from library_manager.services import (
    calculate_average_pages,
    calculate_total_pages,
    filter_by_year,
    find_by_author,
    find_by_isbn,
    find_by_title,
    find_largest_book,
)


def test_find_by_author_is_case_insensitive(sample_books: list[Book]) -> None:
    result = find_by_author(sample_books, "  франко ")
    assert [book.title for book in result] == ["Захар Беркут"]


def test_find_by_author_without_matches(sample_books: list[Book]) -> None:
    assert find_by_author(sample_books, "Котляревський") == []


def test_find_by_title_partial_match(sample_books: list[Book]) -> None:
    result = find_by_title(sample_books, "python")
    assert [book.isbn for book in result] == ["9781492056355"]


def test_find_by_isbn_with_hyphens(sample_books: list[Book]) -> None:
    book = find_by_isbn(sample_books, "978-1-4920-5635-5")
    assert book is not None
    assert book.title == "Fluent Python"


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (2019, 2021, {"Кобзар", "Лісова пісня", "Тіні забутих предків"}),
        (2022, 2022, {"Fluent Python"}),  # межі включно
        (1990, 2000, set()),
    ],
)
def test_filter_by_year(sample_books: list[Book], start: int, end: int, expected: set[str]) -> None:
    assert {book.title for book in filter_by_year(sample_books, start, end)} == expected


def test_largest_book(sample_books: list[Book]) -> None:
    largest = find_largest_book(sample_books)
    assert largest is not None
    assert (largest.title, largest.pages) == ("Fluent Python", 1012)


def test_average_pages_uses_approx(sample_books: list[Book]) -> None:
    # (704 + 192 + 224 + 160 + 1012) / 5 = 458.4
    assert calculate_average_pages(sample_books) == pytest.approx(458.4)
    assert calculate_total_pages(sample_books) == 2292


def test_empty_catalog() -> None:
    assert find_largest_book([]) is None
    assert calculate_average_pages([]) == 0.0
    assert calculate_total_pages([]) == 0
    assert find_by_author([], "Шевченко") == []
