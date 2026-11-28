"""Демонстраційний сценарій об'єктної моделі (ЛР4).

Запуск: python -m book_catalog.domain.main
"""

from book_catalog.domain.dto import BookPayload
from book_catalog.domain.models import Author, Book, BookCatalog, EBook, LibraryRegistry
from book_catalog.domain.protocols import HasId
from book_catalog.domain.repositories import InMemoryRepository
from book_catalog.domain.services import (
    ConsoleNotifier,
    CsvBookExporter,
    LibraryService,
    ReportService,
)
from book_catalog.domain.value_objects import ISBN, PublicationInfo
from book_catalog.exceptions import LibraryError

PAYLOADS: list[BookPayload] = [
    {
        "isbn": "9789660315105",
        "title": "Кобзар",
        "author": "Тарас Шевченко",
        "year": 2019,
        "pages": 704,
        "publisher": "Дніпро",
    },
    {"isbn": "9789660145726", "title": "Лісова пісня", "author": "Леся Українка", "year": 2021, "pages": 192},
    {
        "isbn": "978-617-585-023-7",
        "title": "Захар Беркут",
        "author": "Іван Франко",
        "year": 2018,
        "pages": 224,
        "publisher": "Фоліо",
    },
    {
        "isbn": "9789660394322",
        "title": "Тіні забутих предків",
        "author": "Михайло Коцюбинський",
        "year": 2020,
        "pages": 160,
    },
]


def main() -> None:
    repository = InMemoryRepository[Book]()
    service = LibraryService(repository=repository, notifier=ConsoleNotifier())

    print("=== Імпорт книг з TypedDict payloads ===")
    service.import_payloads(PAYLOADS)

    fluent = EBook(
        isbn=ISBN("978-1-4920-5635-5"),
        title="Fluent Python",
        author=Author("Luciano", "Ramalho"),
        publication=PublicationInfo(2022, "O'Reilly"),
        _pages=1012,
        file_format="EPUB",
        size_mb=14.5,
    )
    service.add_book(fluent)

    print("\n=== Обробка помилок domain model ===")
    try:
        service.add_book(fluent)
    except LibraryError as error:
        print("DuplicateBookError:", error)
    for bad in ("9789660315100", "12345"):
        try:
            ISBN(bad)
        except ValueError as error:
            print("ValueError:", error)
    try:
        fluent.pages = -1
    except ValueError as error:
        print("ValueError:", error)

    print("\n=== Пошук і фільтрація (LibraryService) ===")
    print("Автор «Франко»:", [str(b) for b in service.search_by_author("франко")])
    print("Назва «python»:", [str(b) for b in service.search_by_title("python")])
    print("Роки 2019–2021:")
    for book in service.filter_by_year(2019, 2021):
        print("  ", book.describe())
    largest = service.largest_book()
    print("Найбільша книга:", largest.describe() if largest else "—")

    print("\n=== Composition: LibraryRegistry → BookCatalog → Book ===")
    registry = LibraryRegistry("Бібліотека ЛНУ")
    for book in repository.all():
        name = "Програмування" if isinstance(book, EBook) else "Українська література"
        registry.catalog(name).add(book)
    for name, catalog in registry.catalogs.items():
        print(f"  {name}: {len(catalog)} книг(и), {catalog.total_pages} с.")
    literature: BookCatalog = registry.catalog("Українська література")
    print("  __getitem__:", literature["978-966-03-1510-5"])
    print("  __contains__:", ISBN("9781492056355") in literature, fluent in registry.catalog("Програмування"))
    print("  Усього в реєстрі (__len__):", len(registry))

    print("\n=== Protocol та value objects ===")
    print("isinstance(fluent, HasId):", isinstance(fluent, HasId))
    print("ISBN __str__:", fluent.isbn)
    print("PublicationInfo order=True:", PublicationInfo(2018) < PublicationInfo(2022))
    print("Book __lt__ (за сторінками):", sorted(repository.all())[0])

    print("\n=== ReportService + CsvBookExporter (DI) ===")
    report = ReportService(repository, CsvBookExporter())
    print(report.summary())
    print(report.export())


if __name__ == "__main__":
    main()
