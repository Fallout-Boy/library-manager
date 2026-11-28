"""Application/service layer: сервіси пошуку, звітів і експорту."""

import json
from abc import ABC, abstractmethod
from collections.abc import Iterable

from library_manager.domain.dto import BookPayload, book_from_payload, book_to_payload
from library_manager.domain.models import Book
from library_manager.domain.protocols import Notifier
from library_manager.domain.repositories import Repository
from library_manager.exceptions import DuplicateBookError


# ---------- Notifier implementations (задовольняють Protocol без наслідування) ----------
class ConsoleNotifier:
    def notify(self, message: str) -> None:
        print(f"[notify] {message}")


class MemoryNotifier:
    """Зберігає повідомлення у списку — зручно для тестів."""

    def __init__(self) -> None:
        self.messages: list[str] = []

    def notify(self, message: str) -> None:
        self.messages.append(message)


# ---------- Exporters: ABC + inheritance ----------
class BookExporter(ABC):
    """Абстрактний exporter (template method export → format_books)."""

    extension: str = "txt"

    def export(self, books: Iterable[Book]) -> str:
        return self.format_books(sorted(books, key=lambda book: book.title))

    @abstractmethod
    def format_books(self, books: list[Book]) -> str: ...


class CsvBookExporter(BookExporter):
    extension = "csv"

    def format_books(self, books: list[Book]) -> str:
        lines = ["isbn,title,author,year,pages"]
        lines += [f"{b.id},{b.title},{b.author},{b.year},{b.pages}" for b in books]
        return "\n".join(lines)


class JsonBookExporter(BookExporter):
    extension = "json"

    def format_books(self, books: list[Book]) -> str:
        payloads = [book_to_payload(book) for book in books]
        return json.dumps(payloads, ensure_ascii=False, indent=2)


# ---------- Application services (dependency injection через constructor) ----------
class LibraryService:
    """Use cases каталогу: додавання, пошук, фільтрація."""

    def __init__(self, repository: Repository[Book], notifier: Notifier) -> None:
        self._repository = repository
        self._notifier = notifier

    def add_book(self, book: Book) -> None:
        if self._repository.get(book.id) is not None:
            raise DuplicateBookError(f"Книга з ISBN {book.isbn} вже існує")
        self._repository.add(book)
        self._notifier.notify(f"Додано книгу {book}")

    def import_payloads(self, payloads: Iterable[BookPayload]) -> int:
        added = 0
        for payload in payloads:
            self.add_book(book_from_payload(payload))
            added += 1
        return added

    def search_by_author(self, author: str) -> list[Book]:
        query = author.strip().lower()
        return [b for b in self._repository.all() if query in b.author.full_name.lower()]

    def search_by_title(self, title: str) -> list[Book]:
        query = title.strip().lower()
        return [b for b in self._repository.all() if query in b.title.lower()]

    def filter_by_year(self, start: int, end: int) -> list[Book]:
        books = [b for b in self._repository.all() if start <= b.year <= end]
        return sorted(books, key=lambda book: book.publication)

    def largest_book(self) -> Book | None:
        books = self._repository.all()
        return max(books) if books else None  # max використовує Book.__lt__


class ReportService:
    """Search/reporting service: статистика та експорт через абстракцію."""

    def __init__(self, repository: Repository[Book], exporter: BookExporter) -> None:
        self._repository = repository
        self._exporter = exporter

    def summary(self) -> dict[str, float]:
        books = self._repository.all()
        total = sum(book.pages for book in books)
        return {
            "books": len(books),
            "total_pages": total,
            "average_pages": round(total / len(books), 2) if books else 0.0,
        }

    def export(self) -> str:
        return self._exporter.export(self._repository.all())
