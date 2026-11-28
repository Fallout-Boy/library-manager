"""NumPy-реалізації числової статистики каталогу (vectorization)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from book_catalog.models import Book
from book_catalog.performance.analytics import AuthorStats, PageStatistics, normalize_author

IntArray = npt.NDArray[np.int64]


@dataclass(frozen=True)
class CatalogArrays:
    """Колонкове представлення каталогу: окремий numpy-масив для кожного поля."""

    authors: list[str]  # author_codes[i] -> authors[code]
    author_codes: IntArray
    years: IntArray
    pages: IntArray


def to_arrays(books: Sequence[Book]) -> CatalogArrays:
    """Одноразове перетворення list[Book] -> масиви (вартість вимірюється окремо)."""
    codes: dict[str, int] = {}
    author_codes = np.fromiter(
        (codes.setdefault(normalize_author(book.author), len(codes)) for book in books),
        dtype=np.int64,
        count=len(books),
    )
    years = np.fromiter((book.year for book in books), dtype=np.int64, count=len(books))
    pages = np.fromiter((book.pages for book in books), dtype=np.int64, count=len(books))
    return CatalogArrays(list(codes), author_codes, years, pages)


def page_statistics_numpy(pages: IntArray) -> PageStatistics:
    if pages.size == 0:
        return PageStatistics(0, 0.0, 0, 0, 0.0)
    return PageStatistics(
        int(pages.size), float(pages.mean()), int(np.min(pages)), int(np.max(pages)), float(pages.std())
    )


def filter_by_year_mask(arrays: CatalogArrays, year_from: int, year_to: int) -> npt.NDArray[np.bool_]:
    return (arrays.years >= year_from) & (arrays.years <= year_to)


def largest_book_index(arrays: CatalogArrays) -> int:
    return int(np.argmax(arrays.pages))


def author_statistics_numpy(arrays: CatalogArrays) -> dict[str, AuthorStats]:
    """Групова статистика без Python-циклу по книгах: bincount + reduceat."""
    codes, pages = arrays.author_codes, arrays.pages
    groups = len(arrays.authors)
    counts = np.bincount(codes, minlength=groups)
    totals = np.bincount(codes, weights=pages, minlength=groups)
    squares = np.bincount(codes, weights=pages.astype(np.float64) ** 2, minlength=groups)
    averages = totals / counts
    stds = np.sqrt(np.maximum(squares / counts - averages**2, 0.0))

    order = np.argsort(codes, kind="stable")  # min/max: сортування за автором + reduceat
    starts = np.concatenate(([0], np.cumsum(counts)[:-1]))
    minimums = np.minimum.reduceat(pages[order], starts)
    maximums = np.maximum.reduceat(pages[order], starts)

    return {
        author: AuthorStats(
            author,
            int(counts[i]),
            int(totals[i]),
            float(averages[i]),
            int(minimums[i]),
            int(maximums[i]),
            float(stds[i]),
        )
        for i, author in enumerate(arrays.authors)
    }
