"""Демонстрація persistence layer (ЛР7).

Перед запуском: alembic upgrade head
Запуск: python -m book_catalog.persistence.main
"""

from sqlalchemy import delete
from sqlalchemy.schema import CreateTable

from book_catalog.persistence.database import get_database_url, make_engine, make_session_factory
from book_catalog.persistence.dbapi import find_books_by_author, sqlite_path
from book_catalog.persistence.models import AuthorModel, BookModel
from book_catalog.persistence.repositories import AuthorRepository, BookRepository
from book_catalog.persistence.services import CatalogService, NewBook, PersistenceError


def print_books(title: str, books: list[BookModel]) -> None:
    print(f"\n{title}")
    for book in books:
        print(f"  #{book.id:<3} {book.title:24.24} {book.author.name:22.22} {book.year}  {book.pages:5} с.")


def main() -> None:
    url = get_database_url()
    engine = make_engine(url)
    sessions = make_session_factory(engine)
    service = CatalogService(sessions)
    print(f"База даних: {url}")

    print("\n=== SQL, який SQLAlchemy генерує для таблиці books ===")
    print(str(CreateTable(BookModel.__table__).compile(engine)).strip())  # type: ignore[arg-type]

    with sessions() as session:  # демонстрація запускається на чистих даних
        session.execute(delete(AuthorModel))
        session.commit()

    print("\n=== CREATE: автор разом із книгами (одна транзакція) ===")
    service.add_author_with_books(
        "Тарас Шевченко",
        [NewBook("Кобзар", 2019, 704, "9789660315105"), NewBook("Гайдамаки", 2017, 128, "9786170961003")],
    )
    service.add_author_with_books(
        "Іван Франко",
        [
            NewBook("Захар Беркут", 2018, 224, "9786175850237"),
            NewBook("Лис Микита", 2016, 176, "9786171234567"),
        ],
    )
    service.add_author_with_books(
        "Михайло Коцюбинський",
        [
            NewBook("Тіні забутих предків", 2020, 160, "9789660394322"),
            NewBook("Intermezzo", 2022, 96, "9786176790150"),
        ],
    )
    kobzar = service.add_book("Luciano Ramalho", NewBook("Fluent Python", 2022, 1012, "9781492056355"))
    print(f"Додано книгу через add_book(): {kobzar}")

    with sessions() as session:
        books = BookRepository(session)
        print_books("=== READ: усі книги ===", books.list_all())
        print_books("=== Пошук за автором (ORM, JOIN): 'франко' ===", books.search_by_author("франко"))

    print("\n=== DB-API (sqlite3), parameterized query: 'коцюб' ===")
    for row in find_books_by_author(sqlite_path(url), "коцюб"):
        print("  ", row)

    print("\n=== UPDATE ===")
    updated = service.update_book(kobzar.id, pages=1014, year=2022)
    print(f"Оновлено: {updated}")
    with sessions() as session:
        authors = AuthorRepository(session)
        author = authors.get_by_name("Тарас Шевченко")
        assert author is not None
        print(f"Оновлено автора: {authors.update(author.id, 'Тарас Григорович Шевченко')}")
        session.commit()

    print("\n=== DELETE ===")
    with sessions() as session:
        gaidamaky = next(b for b in BookRepository(session).list_all() if b.title == "Гайдамаки")
    print(f"delete_book({gaidamaky.id}) -> {service.delete_book(gaidamaky.id)}")

    with sessions() as session:
        books = BookRepository(session)
        print_books("=== Книги 2018–2020 рр. ===", books.filter_by_year(2018, 2020))
        largest = books.largest_book()
        print(
            f"\nНайбільша книга: {largest.title if largest else '—'} ({largest.pages if largest else 0} с.)"
        )
        print(f"Середня кількість сторінок (AVG): {books.average_pages():.2f}")
        print("\nСтатистика авторів (JOIN + GROUP BY, COUNT/SUM/AVG):")
        for stats in books.author_statistics():
            print(
                f"  {stats.author:22} книг={stats.books}  сторінок={stats.total_pages:5}  "
                f"середнє={stats.average_pages}"
            )
        before = books.count()

    print("\n=== ROLLBACK: друга книга порушує CHECK (pages > 0) ===")
    try:
        service.add_author_with_books(
            "Леся Українка",
            [NewBook("Лісова пісня", 2021, 192, "9789660145726"), NewBook("Бракована книга", 2021, 0)],
        )
    except PersistenceError as error:
        print(f"PersistenceError: {error.__class__.__name__} <- {type(error.__cause__).__name__}")
    with sessions() as session:
        after = BookRepository(session).count()
        lesya = AuthorRepository(session).get_by_name("Леся Українка")
    print(f"Книг до: {before}, після: {after}; автор у БД: {lesya}")

    print("\n=== IntegrityError: повторний ISBN ===")
    try:
        service.add_book("Тарас Шевченко", NewBook("Кобзар (дублікат)", 2023, 700, "9789660315105"))
    except PersistenceError as error:
        print(f"PersistenceError: {error} (cause: {type(error.__cause__).__name__})")

    print("\n=== Каскадне видалення автора ===")
    with sessions() as session:
        franko = AuthorRepository(session).get_by_name("Іван Франко")
        assert franko is not None
        franko_id = franko.id
    print(f"delete_author({franko_id}) -> {service.delete_author(franko_id)}")
    with sessions() as session:
        print(f"Книг Франка після видалення: {len(BookRepository(session).search_by_author('франко'))}")


if __name__ == "__main__":
    main()
