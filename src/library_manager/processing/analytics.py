"""Сортування, агрегація та статистика каталогу книг."""

from collections.abc import Callable
from typing import Any

from library_manager.processing.data import BOOK_FIELDS
from library_manager.processing.decorators import measure_time, track_operation


@measure_time
@track_operation
def calculate_average_pages(books: list[dict]) -> float:
    if not books:
        return 0.0
    # generator expression: проміжний list не створюється
    return sum(book["pages"] for book in books) / len(books)


@track_operation
def calculate_total_pages(books: list[dict]) -> int:
    return sum(book["pages"] for book in books)


@track_operation
def find_largest_book(books: list[dict]) -> dict | None:
    if not books:
        return None
    return max(books, key=lambda book: book["pages"])


@track_operation
def sort_books(
    books: list[dict],
    field: str = "pages",
    reverse: bool = True,
) -> list[dict]:
    """Універсальне сортування за будь-яким полем (sorted + lambda)."""
    return sorted(books, key=lambda book: book[field], reverse=reverse)


def get_year_range(books: list[dict]) -> tuple[int, int]:
    """Повертає tuple (найменший рік, найбільший рік)."""
    years = [book["year"] for book in books]  # list comprehension
    return min(years), max(years)


def calculate_average_values(*values: float) -> float:
    """*args: середнє довільної кількості значень."""
    if not values:
        return 0.0
    return sum(values) / len(values)


def create_book_record(**fields: Any) -> dict:
    """**kwargs: створення запису книги з іменованих аргументів."""
    missing = [name for name in BOOK_FIELDS if name not in fields]
    if missing:
        raise ValueError(f"Відсутні поля: {', '.join(missing)}")
    return dict(fields)


def create_min_pages_filter(minimum: int) -> Callable[[dict], bool]:
    """Closure: predicate пам'ятає значення minimum."""

    def predicate(book: dict) -> bool:
        return book["pages"] >= minimum

    return predicate


def create_year_filter(start: int, end: int) -> Callable[[dict], bool]:
    """Closure для фільтра за роком видання."""

    def predicate(book: dict) -> bool:
        return start <= book["year"] <= end

    return predicate
