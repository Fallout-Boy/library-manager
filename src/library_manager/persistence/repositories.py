"""Repository Pattern: доступ до таблиць authors і books через SQLAlchemy ORM.

Repositories не викликають commit — межами транзакції керує service layer.
"""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from library_manager.persistence.models import AuthorModel, BookModel

BOOK_FIELDS = frozenset({"title", "year", "pages", "isbn", "author_id"})


@dataclass(frozen=True, slots=True)
class AuthorStatistics:
    author: str
    books: int
    total_pages: int
    average_pages: float


class AuthorRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, name: str) -> AuthorModel:
        author = AuthorModel(name=name.strip())
        self._session.add(author)
        self._session.flush()  # отримати id без commit
        return author

    def get(self, author_id: int) -> AuthorModel | None:
        return self._session.get(AuthorModel, author_id)

    def get_by_name(self, name: str) -> AuthorModel | None:
        return self._session.scalar(select(AuthorModel).where(AuthorModel.name == name.strip()))

    def list_all(self) -> list[AuthorModel]:
        return list(self._session.scalars(select(AuthorModel).order_by(AuthorModel.name)))

    def update(self, author_id: int, name: str) -> AuthorModel | None:
        author = self.get(author_id)
        if author is not None:
            author.name = name.strip()
            self._session.flush()
        return author

    def delete(self, author_id: int) -> bool:
        author = self.get(author_id)
        if author is None:
            return False
        self._session.delete(author)  # книги видаляються каскадно
        self._session.flush()
        return True


class BookRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, *, title: str, author_id: int, year: int, pages: int,
            isbn: str | None = None) -> BookModel:
        book = BookModel(title=title.strip(), author_id=author_id, year=year, pages=pages, isbn=isbn)
        self._session.add(book)
        self._session.flush()
        return book

    def get(self, book_id: int) -> BookModel | None:
        return self._session.get(BookModel, book_id)

    def list_all(self, *, limit: int | None = None, offset: int = 0) -> list[BookModel]:
        statement = select(BookModel).order_by(BookModel.id).offset(offset).limit(limit)
        return list(self._session.scalars(statement))

    def update(self, book_id: int, **fields: Any) -> BookModel | None:
        unknown = set(fields) - BOOK_FIELDS
        if unknown:
            raise ValueError(f"Unknown book fields: {', '.join(sorted(unknown))}")
        book = self.get(book_id)
        if book is not None:
            for name, value in fields.items():
                setattr(book, name, value)
            self._session.flush()
        return book

    def delete(self, book_id: int) -> bool:
        book = self.get(book_id)
        if book is None:
            return False
        self._session.delete(book)
        self._session.flush()
        return True

    def search_by_author(self, name: str) -> list[BookModel]:
        statement = (
            select(BookModel)
            .join(AuthorModel, BookModel.author_id == AuthorModel.id)
            .where(func.lower(AuthorModel.name).contains(name.strip().lower()))
            .order_by(BookModel.year)
        )
        return list(self._session.scalars(statement))

    def filter_by_year(self, start: int, end: int) -> list[BookModel]:
        statement = (
            select(BookModel).where(BookModel.year.between(start, end)).order_by(BookModel.year)
        )
        return list(self._session.scalars(statement))

    def largest_book(self) -> BookModel | None:
        statement = select(BookModel).order_by(BookModel.pages.desc(), BookModel.id).limit(1)
        return self._session.scalar(statement)

    def average_pages(self) -> float:
        value = self._session.scalar(select(func.avg(BookModel.pages)))
        return float(value) if value is not None else 0.0

    def count(self) -> int:
        return self._session.scalar(select(func.count(BookModel.id))) or 0

    def author_statistics(self) -> list[AuthorStatistics]:
        """JOIN + GROUP BY: COUNT, SUM, AVG для кожного автора."""
        statement = (
            select(
                AuthorModel.name,
                func.count(BookModel.id),
                func.sum(BookModel.pages),
                func.avg(BookModel.pages),
            )
            .join(BookModel, BookModel.author_id == AuthorModel.id)
            .group_by(AuthorModel.name)
            .order_by(func.count(BookModel.id).desc(), AuthorModel.name)
        )
        return [
            AuthorStatistics(name, count, int(total), round(float(average), 2))
            for name, count, total, average in self._session.execute(statement)
        ]
