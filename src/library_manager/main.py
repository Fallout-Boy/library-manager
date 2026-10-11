"""Точка входу консольного застосунку «Система обліку книг»."""

from library_manager.exceptions import LibraryError
from library_manager.models import Book
from library_manager.services import (
    add_book,
    calculate_average_pages,
    calculate_total_pages,
    filter_by_year,
    find_by_author,
    find_by_isbn,
    find_by_title,
    find_largest_book,
)


def create_demo_books() -> list[Book]:
    return [
        Book("9789660315105", "Кобзар", "Тарас Шевченко", 2019, 704),
        Book("9789660145726", "Лісова пісня", "Леся Українка", 2021, 192),
        Book("9786175850237", "Захар Беркут", "Іван Франко", 2018, 224),
        Book("9789660394322", "Тіні забутих предків", "Михайло Коцюбинський", 2020, 160),
        Book("9786176790150", "Intermezzo", "Михайло Коцюбинський", 2022, 96),
        Book("9781492056355", "Fluent Python", "Luciano Ramalho", 2022, 1012),
        Book("9781593279288", "Python Crash Course", "Eric Matthes", 2019, 544),
    ]


def print_books(title: str, books: list[Book]) -> None:
    print(f"\n{title}")
    print("-" * 78)
    if not books:
        print("(немає книг)")
    for book in books:
        print(
            f"{book.isbn:14} {book.title:22.22} "
            f"{book.author:22.22} {book.year:5} {book.pages:6}"
        )


def read_int(prompt: str) -> int:
    """Validation input: повторює запит, доки не введено ціле число."""
    while True:
        raw = input(prompt).strip()
        try:
            return int(raw)
        except ValueError:
            print("Помилка: потрібно ввести ціле число.")


def input_book() -> Book:
    isbn = input("ISBN: ")
    title = input("Назва: ")
    author = input("Автор: ")
    year = read_int("Рік видання: ")
    pages = read_int("Кількість сторінок: ")
    return Book(isbn, title, author, year, pages)


def print_menu() -> None:
    print()
    print("1. Показати всі книги")
    print("2. Додати книгу")
    print("3. Знайти книгу за ISBN")
    print("4. Знайти книги автора")
    print("5. Знайти книги за назвою")
    print("6. Книги за роками видання")
    print("7. Статистика каталогу")
    print("0. Вихід")


def show_statistics(books: list[Book]) -> None:
    print(f"\nКількість книг: {len(books)}")
    print(f"Загальна кількість сторінок: {calculate_total_pages(books)}")
    print(f"Середня кількість сторінок: {calculate_average_pages(books):.1f}")
    largest = find_largest_book(books)
    if largest is not None:
        print(f"Найбільша книга: {largest.short_info}, {largest.pages} с.")


def run_menu(books: list[Book]) -> None:
    while True:
        print_menu()
        command = input("Оберіть команду: ").strip()
        if command == "1":
            print_books("Каталог", books)
        elif command == "2":
            try:
                add_book(books, input_book())
                print("Книгу додано.")
            except LibraryError as error:
                print(f"Помилка: {error}")
        elif command == "3":
            book = find_by_isbn(books, input("ISBN: "))
            print(book.short_info if book else "Книгу не знайдено.")
        elif command == "4":
            print_books("Результат пошуку", find_by_author(books, input("Автор: ")))
        elif command == "5":
            print_books("Результат пошуку", find_by_title(books, input("Назва: ")))
        elif command == "6":
            start = read_int("Від року: ")
            end = read_int("До року: ")
            print_books(f"Книги {start}–{end}", filter_by_year(books, start, end))
        elif command == "7":
            show_statistics(books)
        elif command == "0":
            print("До побачення.")
            break
        else:
            print("Невідома команда.")


def main() -> None:
    books = create_demo_books()
    print_books("Каталог бібліотеки", books)
    print_books("Книги автора «Коцюбинський»", find_by_author(books, "Коцюбинський"))
    print_books("Книги, видані у 2020–2022 рр.", filter_by_year(books, 2020, 2022))
    show_statistics(books)
    found = find_by_isbn(books, "978-1-59327-928-8")
    print("\nПошук за ISBN 978-1-59327-928-8:", found.short_info if found else "—")
    run_menu(books)


if __name__ == "__main__":
    main()
