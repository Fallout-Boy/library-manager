"""Transformation stage: нормалізація записів."""

from collections.abc import Iterable, Iterator

from library_manager.streaming.models import BookRecord


def _collapse_spaces(text: str) -> str:
    return " ".join(text.split())


def normalize_books(books: Iterable[BookRecord]) -> Iterator[BookRecord]:
    """Прибирає зайві пробіли в назві та імені автора."""
    for book in books:
        yield book._replace(
            title=_collapse_spaces(book.title),
            author=_collapse_spaces(book.author),
        )


def to_short_view(books: Iterable[BookRecord]) -> Iterator[str]:
    """Коротке текстове представлення книги (generator expression)."""
    return (f"{b.title} — {b.author} ({b.year}, {b.pages} с.)" for b in books)
