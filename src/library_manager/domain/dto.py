"""DTO для зовнішніх даних (TypedDict) та перетворення у domain objects."""

from typing import NotRequired, TypedDict

from library_manager.domain.models import Author, Book
from library_manager.domain.value_objects import ISBN, PublicationInfo


class BookPayload(TypedDict):
    """Формат книги у зовнішньому JSON/CSV (не є domain entity)."""

    isbn: str
    title: str
    author: str
    year: int
    pages: int
    publisher: NotRequired[str]


def parse_author(full_name: str) -> Author:
    first, _, last = full_name.strip().partition(" ")
    return Author(first_name=first, last_name=last)


def book_from_payload(data: BookPayload) -> Book:
    return Book(
        isbn=ISBN(data["isbn"]),
        title=data["title"].strip(),
        author=parse_author(data["author"]),
        publication=PublicationInfo(year=data["year"], publisher=data.get("publisher", "—")),
        _pages=data["pages"],
    )


def book_to_payload(book: Book) -> BookPayload:
    return {
        "isbn": book.isbn.value,
        "title": book.title,
        "author": book.author.full_name,
        "year": book.year,
        "pages": book.pages,
        "publisher": book.publication.publisher,
    }
