"""Business logic системи обліку книг."""

from library_manager.exceptions import BookValidationError, DuplicateBookError
from library_manager.models import Book

MIN_YEAR = 1450  # configuration constant: рік появи книгодрукування
MAX_YEAR = 2026


def normalize_isbn(isbn: str) -> str:
    return isbn.replace("-", "").replace(" ", "").strip()


def validate_book(book: Book) -> None:
    isbn = normalize_isbn(book.isbn)
    if not (isbn.isdigit() and len(isbn) in (10, 13)):
        raise BookValidationError(f"Некоректний ISBN: {book.isbn!r}")
    if not book.title.strip():
        raise BookValidationError("Назва книги не може бути порожньою")
    if not book.author.strip():
        raise BookValidationError("Автор не може бути порожнім")
    if not MIN_YEAR <= book.year <= MAX_YEAR:
        raise BookValidationError(
            f"Рік видання має бути в межах {MIN_YEAR}–{MAX_YEAR}"
        )
    if book.pages <= 0:
        raise BookValidationError("Кількість сторінок має бути більшою за 0")


def add_book(books: list[Book], book: Book) -> None:
    validate_book(book)
    book.isbn = normalize_isbn(book.isbn)
    if find_by_isbn(books, book.isbn) is not None:
        raise DuplicateBookError(f"Книга з ISBN {book.isbn} вже існує")
    books.append(book)


def find_by_isbn(books: list[Book], isbn: str) -> Book | None:
    isbn = normalize_isbn(isbn)
    for book in books:
        if book.isbn == isbn:
            return book
    return None


def find_by_author(books: list[Book], author: str) -> list[Book]:
    query = author.strip().lower()
    return [book for book in books if query in book.author.lower()]


def find_by_title(books: list[Book], title: str) -> list[Book]:
    query = title.strip().lower()
    return [book for book in books if query in book.title.lower()]


def filter_by_year(books: list[Book], start: int, end: int) -> list[Book]:
    return [book for book in books if start <= book.year <= end]


def find_largest_book(books: list[Book]) -> Book | None:
    if not books:
        return None
    return max(books, key=lambda book: book.pages)


def calculate_total_pages(books: list[Book]) -> int:
    return sum(book.pages for book in books)


def calculate_average_pages(books: list[Book]) -> float:
    if not books:
        return 0.0
    return calculate_total_pages(books) / len(books)
