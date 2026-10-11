"""Validation записів CSV і перетворення у domain object Book."""

from library_manager.domain.dto import parse_author
from library_manager.domain.models import Book
from library_manager.domain.value_objects import ISBN, PublicationInfo
from library_manager.importer.exceptions import RecordValidationError


def _text(row: dict[str, str], field: str, line_number: int) -> str:
    value = (row.get(field) or "").strip()
    if not value:
        raise RecordValidationError(
            f"Field {field!r} is empty", line_number=line_number, field=field
        )
    return " ".join(value.split())


def _integer(row: dict[str, str], field: str, line_number: int) -> int:
    try:
        return int(row[field])
    except (KeyError, TypeError, ValueError) as error:
        raise RecordValidationError(
            f"Field {field!r} must be an integer, got {row.get(field)!r}",
            line_number=line_number, field=field,
        ) from error


def parse_book(row: dict[str, str], *, line_number: int,
               min_year: int, max_year: int) -> Book:
    try:
        isbn = ISBN(row.get("isbn") or "")
    except ValueError as error:
        raise RecordValidationError(
            "Invalid ISBN", line_number=line_number, field="isbn"
        ) from error

    title = _text(row, "title", line_number)
    author = _text(row, "author", line_number)

    year = _integer(row, "year", line_number)
    if not min_year <= year <= max_year:
        raise RecordValidationError(
            f"Year {year} is outside allowed range {min_year}..{max_year}",
            line_number=line_number, field="year",
        )

    pages = _integer(row, "pages", line_number)
    if pages <= 0:
        raise RecordValidationError(
            f"Pages must be > 0, got {pages}", line_number=line_number, field="pages"
        )

    return Book(isbn, title, parse_author(author), PublicationInfo(year), pages)
