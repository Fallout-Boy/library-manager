"""Демонстрація модуля обробки даних каталогу книг (ЛР2).

Запуск: python -m library_manager.processing.main
"""

from library_manager.processing.analytics import (
    calculate_average_pages,
    calculate_average_values,
    calculate_total_pages,
    create_book_record,
    create_min_pages_filter,
    create_year_filter,
    find_largest_book,
    get_year_range,
    sort_books,
)
from library_manager.processing.data import books
from library_manager.processing.decorators import operation_history
from library_manager.processing.processors import (
    count_books_by_author,
    create_isbn_index,
    filter_by_year,
    filter_items,
    find_by_author,
    get_books,
    get_unique_authors,
    group_by_author,
)


def print_books(title: str, items: list[dict]) -> None:
    print(f"\n{title}")
    print("-" * 76)
    for book in items:
        print(
            f"{book['isbn']:14} {book['title']:22.22} "
            f"{book['author']:21.21} {book['year']:5} {book['pages']:6}"
        )


def main() -> None:
    print_books("Каталог книг", books)

    authors = get_unique_authors(books)
    print(f"\nУнікальних авторів: {len(authors)}")
    print("Іван Франко є в каталозі:", "Іван Франко" in authors)

    year_range = get_year_range(books)
    print(f"Діапазон років видання (tuple): {year_range}")

    print(f"\nЗагальна кількість сторінок: {calculate_total_pages(books)}")
    average = calculate_average_pages(books)
    print(f"Середня кількість сторінок: {average:.2f}")

    largest = find_largest_book(books)
    if largest:
        print(f"Найбільша книга: {largest['title']} ({largest['pages']} с.)")

    print_books("Сортування за кількістю сторінок (спадання)", sort_books(books)[:5])
    print_books("Сортування за назвою", sort_books(books, field="title", reverse=False)[:5])

    print("\nКількість книг за авторами (Counter.most_common(3)):")
    for author, count in count_books_by_author(books).most_common(3):
        print(f"  {author:22} {count}")

    print("\nГрупування за автором (defaultdict):")
    for author, members in group_by_author(books).items():
        titles = ", ".join(book["title"] for book in members)
        print(f"  {author:22} -> {titles}")

    index = create_isbn_index(books)
    print("\nПошук у dict-index за ISBN 9781492056355:",
          index.get("9781492056355", {}).get("title"))
    found = get_books(index, "9789660315105", "9780134685991", "0000000000000")
    print("Пошук декількох ISBN через *args:", [book["title"] for book in found])

    print_books("Книги автора «Франко»", find_by_author(books, "Франко"))
    print_books("Книги 2020–2022 рр. (tuple-діапазон)", filter_by_year(books, (2020, 2022)))

    is_large = create_min_pages_filter(500)
    print_books("Книги від 500 сторінок (closure)", filter_items(books, is_large))

    is_recent = create_year_filter(2021, 2022)
    recent_large = [b for b in books if is_recent(b) and is_large(b)]
    print_books("Книги 2021–2022 рр. від 500 сторінок (два closures)", recent_large)

    print("\nСереднє через *args:", calculate_average_values(704, 192, 224, 1012))
    new_book = create_book_record(
        isbn="9786170000006", title="Місто", author="Валер'ян Підмогильний",
        year=2023, pages=320,
    )
    print("Запис через **kwargs:", new_book)

    print("\nІсторія останніх operations (deque, maxlen=5):", list(operation_history))


if __name__ == "__main__":
    main()
