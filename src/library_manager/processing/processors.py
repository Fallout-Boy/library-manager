"""Пошук, фільтрація та групування записів книг."""

from collections import Counter, defaultdict
from collections.abc import Callable

from library_manager.processing.decorators import track_operation


@track_operation
def create_isbn_index(books: list[dict]) -> dict[str, dict]:
    """dict-index за ISBN (dict comprehension): побудова O(n), пошук O(1)."""
    return {book["isbn"]: book for book in books}


def find_by_isbn_linear(books: list[dict], isbn: str) -> dict | None:
    """Лінійний пошук у list: O(n)."""
    for book in books:
        if book["isbn"] == isbn:
            return book
    return None


def get_books(index: dict[str, dict], *isbns: str) -> list[dict]:
    """*args: отримати декілька книг за довільною кількістю ISBN."""
    return [index[isbn] for isbn in isbns if isbn in index]


@track_operation
def get_unique_authors(books: list[dict]) -> set[str]:
    """Set comprehension: множина унікальних авторів."""
    return {book["author"] for book in books}


@track_operation
def find_by_author(books: list[dict], author: str) -> list[dict]:
    query = author.lower()
    return [book for book in books if query in book["author"].lower()]


@track_operation
def find_by_title(books: list[dict], title: str) -> list[dict]:
    query = title.lower()
    return [book for book in books if query in book["title"].lower()]


def filter_items(
    items: list[dict],
    predicate: Callable[[dict], bool],
) -> list[dict]:
    """Універсальна функція фільтрації (функція вищого порядку)."""
    return [item for item in items if predicate(item)]


@track_operation
def filter_by_year(books: list[dict], year_range: tuple[int, int]) -> list[dict]:
    start, end = year_range  # розпакування tuple
    return filter_items(books, lambda book: start <= book["year"] <= end)


@track_operation
def group_by_author(books: list[dict]) -> dict[str, list[dict]]:
    """Групування через defaultdict(list)."""
    result: defaultdict[str, list[dict]] = defaultdict(list)
    for book in books:
        result[book["author"]].append(book)
    return dict(result)


@track_operation
def count_books_by_author(books: list[dict]) -> Counter[str]:
    """Статистика через Counter."""
    return Counter(book["author"] for book in books)
