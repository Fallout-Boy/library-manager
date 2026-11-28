"""Data models системи обліку книг."""

from dataclasses import dataclass


@dataclass
class Book:
    """Книга в каталозі бібліотеки."""

    isbn: str
    title: str
    author: str
    year: int
    pages: int

    @property
    def short_info(self) -> str:
        return f"{self.title} ({self.author}, {self.year})"
