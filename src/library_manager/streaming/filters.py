"""Validation та filtering stages pipeline."""

from collections import Counter
from collections.abc import Callable, Iterable, Iterator

from library_manager.streaming.models import BookRecord

MIN_YEAR = 1450
MAX_YEAR = 2026


def parse_book(row: dict[str, str]) -> BookRecord:
    """Перетворює row на BookRecord або піднімає ValueError."""
    isbn = (row.get("isbn") or "").replace("-", "").strip()
    title = (row.get("title") or "").strip()
    author = (row.get("author") or "").strip()
    try:
        year = int(row.get("year") or "")
    except ValueError:
        raise ValueError("invalid year") from None
    try:
        pages = int(row.get("pages") or "")
    except ValueError:
        raise ValueError("invalid pages") from None
    if not (isbn.isdigit() and len(isbn) in (10, 13)):
        raise ValueError("invalid isbn")
    if not title or not author:
        raise ValueError("empty title or author")
    if not MIN_YEAR <= year <= MAX_YEAR:
        raise ValueError("invalid year")
    if pages <= 0:
        raise ValueError("invalid pages")
    return BookRecord(isbn, title, author, year, pages)


def validate_books(
    rows: Iterable[dict[str, str]],
    invalid: Counter[str] | None = None,
) -> Iterator[BookRecord]:
    """Пропускає некоректні записи; рахує їх у Counter invalid."""
    for row in rows:
        try:
            book = parse_book(row)
        except (ValueError, TypeError) as error:
            if invalid is not None:
                invalid[str(error)] += 1
            continue
        yield book


def filter_by_author(books: Iterable[BookRecord], author: str) -> Iterator[BookRecord]:
    query = author.lower()
    for book in books:
        if query in book.author.lower():
            yield book


def filter_after_year(books: Iterable[BookRecord], year: int) -> Iterator[BookRecord]:
    for book in books:
        if book.year > year:
            yield book


def find_first(
    books: Iterable[BookRecord],
    predicate: Callable[[BookRecord], bool],
) -> BookRecord | None:
    """Lazy пошук з early termination: зупиняється на першому збігу."""
    for book in books:
        if predicate(book):
            return book
    return None
