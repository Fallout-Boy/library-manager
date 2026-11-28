"""Service layer: use cases каталогу та межі транзакцій."""

from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from library_manager.exceptions import LibraryError
from library_manager.persistence.models import AuthorModel, BookModel
from library_manager.persistence.repositories import AuthorRepository, BookRepository


class PersistenceError(LibraryError):
    """Операцію з базою даних не виконано, зміни скасовано."""


@dataclass(frozen=True, slots=True)
class NewBook:
    title: str
    year: int
    pages: int
    isbn: str | None = None


class CatalogService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def add_author_with_books(self, name: str, books: Sequence[NewBook]) -> AuthorModel:
        """Транзакція: автор і ВСІ його книги зберігаються разом або не зберігається нічого."""
        session = self._session_factory()
        try:
            author = AuthorRepository(session).add(name)
            book_repository = BookRepository(session)
            for book in books:
                if not book.title.strip():
                    raise ValueError("Book title cannot be empty")
                book_repository.add(title=book.title, author_id=author.id, year=book.year,
                                    pages=book.pages, isbn=book.isbn)
            session.commit()  # фіксуємо всі зміни одночасно
            return author
        except (IntegrityError, ValueError) as error:
            session.rollback()  # жодна частина операції не залишається в БД
            raise PersistenceError(f"Автора {name!r} з книгами не додано: {error}") from error
        finally:
            session.close()

    def add_book(self, author_name: str, book: NewBook) -> BookModel:
        with self._session_factory() as session:
            authors = AuthorRepository(session)
            author = authors.get_by_name(author_name) or authors.add(author_name)
            try:
                created = BookRepository(session).add(title=book.title, author_id=author.id,
                                                      year=book.year, pages=book.pages,
                                                      isbn=book.isbn)
                session.commit()
            except IntegrityError as error:
                session.rollback()
                raise PersistenceError(f"Книгу {book.title!r} не додано") from error
            return created

    def update_book(self, book_id: int, **fields: object) -> BookModel | None:
        with self._session_factory() as session:
            book = BookRepository(session).update(book_id, **fields)
            session.commit()
            return book

    def delete_book(self, book_id: int) -> bool:
        with self._session_factory() as session:
            deleted = BookRepository(session).delete(book_id)
            session.commit()
            return deleted

    def delete_author(self, author_id: int) -> bool:
        with self._session_factory() as session:
            deleted = AuthorRepository(session).delete(author_id)
            session.commit()
            return deleted
