"""Очищення та parsing рядків CSV."""

import csv
from collections.abc import Iterable, Iterator


def clean_lines(lines: Iterable[str]) -> Iterator[str]:
    """Пропускає порожні рядки та коментарі."""
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            yield stripped + "\n"


def parse_csv_rows(lines: Iterable[str]) -> Iterator[dict[str, str]]:
    """Перетворює рядки CSV на словники (lazy, через csv.DictReader)."""
    yield from csv.DictReader(lines)
