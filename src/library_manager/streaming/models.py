"""Запис книги, що проходить через pipeline."""

from typing import NamedTuple


class BookRecord(NamedTuple):
    isbn: str
    title: str
    author: str
    year: int
    pages: int
