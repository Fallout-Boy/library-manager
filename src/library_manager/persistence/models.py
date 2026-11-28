"""ORM-моделі: authors 1 ── * books."""

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from library_manager.persistence.database import Base


class AuthorModel(Base):
    __tablename__ = "authors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)

    books: Mapped[list["BookModel"]] = relationship(
        back_populates="author",
        cascade="all, delete-orphan",  # видалення автора видаляє його книги
        order_by="BookModel.year",
    )

    def __repr__(self) -> str:
        return f"AuthorModel(id={self.id}, name={self.name!r})"


class BookModel(Base):
    __tablename__ = "books"
    __table_args__ = (
        CheckConstraint("pages > 0", name="ck_books_pages_positive"),
        CheckConstraint("year BETWEEN 1450 AND 2026", name="ck_books_year_range"),
        UniqueConstraint("isbn", name="uq_books_isbn"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    pages: Mapped[int] = mapped_column(Integer, nullable=False)
    author_id: Mapped[int] = mapped_column(
        ForeignKey("authors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # поле додано міграцією 0002_add_isbn_to_books
    isbn: Mapped[str | None] = mapped_column(String(13), nullable=True)

    author: Mapped[AuthorModel] = relationship(back_populates="books")

    def __repr__(self) -> str:
        return f"BookModel(id={self.id}, title={self.title!r}, year={self.year}, pages={self.pages})"
