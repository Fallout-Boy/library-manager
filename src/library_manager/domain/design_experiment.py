"""Експериментальна частина ЛР4: DI vs без DI, inheritance vs composition.

Запуск: python -m library_manager.domain.design_experiment
"""

import json
from abc import ABC, abstractmethod
from typing import Protocol

from library_manager.domain.dto import parse_author
from library_manager.domain.models import Book
from library_manager.domain.repositories import InMemoryRepository
from library_manager.domain.services import ConsoleNotifier, LibraryService, MemoryNotifier
from library_manager.domain.value_objects import ISBN, PublicationInfo


# ===================== 1. Dependency injection =====================
class TightLibraryService:
    """Варіант A: сервіс сам створює concrete dependencies."""

    def __init__(self) -> None:
        self.repository = InMemoryRepository[Book]()
        self.notifier = ConsoleNotifier()  # жорстка залежність

    def add_book(self, book: Book) -> None:
        self.repository.add(book)
        self.notifier.notify(f"Додано книгу {book}")


# Варіант B — LibraryService(repository, notifier) з services.py


# ============ 2. Inheritance: BaseProcessor → CsvProcessor ============
class BaseBookProcessor(ABC):
    def process(self, raw: str) -> str:
        book = self.parse(raw)
        self.validate(book)
        return self.format(book)

    @abstractmethod
    def parse(self, raw: str) -> Book: ...

    def validate(self, book: Book) -> None:
        if book.pages > 5000:
            raise ValueError("Too many pages")

    @abstractmethod
    def format(self, book: Book) -> str: ...


class CsvToTextProcessor(BaseBookProcessor):
    def parse(self, raw: str) -> Book:
        isbn, title, author, year, pages = raw.split(",")
        return Book(ISBN(isbn), title, parse_author(author), PublicationInfo(int(year)), int(pages))

    def format(self, book: Book) -> str:
        return book.describe()


class CsvToJsonProcessor(CsvToTextProcessor):
    """Нова комбінація формату → ще один subclass (і залежність від CSV-parser)."""

    def format(self, book: Book) -> str:
        return json.dumps({"isbn": book.id, "title": book.title}, ensure_ascii=False)


# ============ 3. Composition: Processor has Parser, Validator, Formatter ============
class Parser(Protocol):
    def parse(self, raw: str) -> Book: ...


class Validator(Protocol):
    def validate(self, book: Book) -> None: ...


class Formatter(Protocol):
    def format(self, book: Book) -> str: ...


class CsvParser:
    def parse(self, raw: str) -> Book:
        isbn, title, author, year, pages = raw.split(",")
        return Book(ISBN(isbn), title, parse_author(author), PublicationInfo(int(year)), int(pages))


class PagesValidator:
    def __init__(self, maximum: int = 5000) -> None:
        self.maximum = maximum

    def validate(self, book: Book) -> None:
        if book.pages > self.maximum:
            raise ValueError("Too many pages")


class TextFormatter:
    def format(self, book: Book) -> str:
        return book.describe()


class JsonFormatter:
    def format(self, book: Book) -> str:
        return json.dumps({"isbn": book.id, "title": book.title}, ensure_ascii=False)


class BookProcessor:
    def __init__(self, parser: Parser, validator: Validator, formatter: Formatter) -> None:
        self.parser = parser
        self.validator = validator
        self.formatter = formatter

    def process(self, raw: str) -> str:
        book = self.parser.parse(raw)
        self.validator.validate(book)
        return self.formatter.format(book)


RAW = "9789660315105,Кобзар,Тарас Шевченко,2019,704"


def main() -> None:
    book = Book(ISBN("9789660145726"), "Лісова пісня", parse_author("Леся Українка"),
                PublicationInfo(2021), 192)

    print("=== DI: варіант A (без DI) ===")
    tight = TightLibraryService()
    tight.add_book(book)  # повідомлення неминуче йде в консоль
    print("Перевірити, що повідомлення надіслано, неможливо без перехоплення stdout")

    print("\n=== DI: варіант B (dependency injection) ===")
    notifier = MemoryNotifier()
    service = LibraryService(InMemoryRepository[Book](), notifier)
    service.add_book(book)
    print("MemoryNotifier.messages:", notifier.messages)
    assert notifier.messages == ["Додано книгу Лісова пісня (Леся Українка)"]
    print("Перевірка assert пройшла: залежність підмінено без зміни LibraryService")

    print("\n=== Inheritance ===")
    print(CsvToTextProcessor().process(RAW))
    print(CsvToJsonProcessor().process(RAW))

    print("\n=== Composition ===")
    parser, validator = CsvParser(), PagesValidator()
    print(BookProcessor(parser, validator, TextFormatter()).process(RAW))
    print(BookProcessor(parser, validator, JsonFormatter()).process(RAW))
    strict = BookProcessor(parser, PagesValidator(maximum=500), TextFormatter())
    try:
        strict.process(RAW)
    except ValueError as error:
        print("PagesValidator(maximum=500):", error)


if __name__ == "__main__":
    main()
