"""Збирання lazy pipeline з окремих stages."""

from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from library_manager.streaming.filters import (
    filter_after_year,
    filter_by_author,
    validate_books,
)
from library_manager.streaming.models import BookRecord
from library_manager.streaming.parsers import clean_lines, parse_csv_rows
from library_manager.streaming.readers import read_many
from library_manager.streaming.transformations import normalize_books


def build_pipeline(
    *paths: Path,
    author: str | None = None,
    after_year: int | None = None,
    invalid: Counter[str] | None = None,
) -> Iterator[BookRecord]:
    """CSV → read → clean → parse → validate → normalize → filter.

    Жоден stage не виконується, доки результат не почнуть споживати.
    """
    lines = read_many(*paths)
    cleaned = clean_lines(lines)
    rows = parse_csv_rows(cleaned)
    valid = validate_books(rows, invalid)
    books: Iterator[BookRecord] = normalize_books(valid)
    if author is not None:
        books = filter_by_author(books, author)
    if after_year is not None:
        books = filter_after_year(books, after_year)
    return books
