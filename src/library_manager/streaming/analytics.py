"""Aggregation stage: статистика за один прохід потоку."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from itertools import accumulate

from library_manager.streaming.models import BookRecord


@dataclass
class CatalogStatistics:
    count: int = 0
    total_pages: int = 0
    largest: BookRecord | None = None
    authors: set[str] = field(default_factory=set)

    @property
    def average_pages(self) -> float:
        return self.total_pages / self.count if self.count else 0.0


def calculate_statistics(books: Iterable[BookRecord]) -> CatalogStatistics:
    """Streaming average та найбільша книга без матеріалізації потоку."""
    stats = CatalogStatistics()
    for book in books:
        stats.count += 1
        stats.total_pages += book.pages
        stats.authors.add(book.author)
        if stats.largest is None or book.pages > stats.largest.pages:
            stats.largest = book
    return stats


def running_average_pages(books: Iterable[BookRecord]) -> Iterator[float]:
    """Поточне (накопичувальне) середнє через itertools.accumulate."""
    totals = accumulate(book.pages for book in books)
    for number, total in enumerate(totals, start=1):
        yield total / number
