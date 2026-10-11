"""Демонстрація потокового конвеєра каталогу книг (ЛР3).

Запуск: python -m library_manager.streaming.main
"""

from collections import Counter
from itertools import count, islice
from pathlib import Path

from library_manager.streaming.analytics import calculate_statistics, running_average_pages
from library_manager.streaming.batches import batched
from library_manager.streaming.iterators import BookShelf, PageCountdown
from library_manager.streaming.pipeline import build_pipeline
from library_manager.streaming.transformations import to_short_view

CATALOG = Path("data/books.csv")
NEW_BOOKS = Path("data/books_new.csv")


def demo_iterators() -> None:
    print("=== Iterable та iterator ===")
    years = [2016, 2019, 2022]
    iterator = iter(years)
    print("next():", next(iterator), next(iterator), next(iterator))
    print("iter(iterator) is iterator:", iter(iterator) is iterator)
    print("Повторний обхід exhausted iterator:", list(iterator))

    shelf = BookShelf(list(islice(build_pipeline(CATALOG), 3)))
    print("BookShelf, перший обхід:", [book.title for book in shelf])
    print("BookShelf, другий обхід:", [book.title for book in shelf])
    print("PageCountdown(5):", list(PageCountdown(5)))


def demo_pipeline() -> None:
    print("\n=== Pipeline: перші N книг після заданого року (islice) ===")
    invalid: Counter[str] = Counter()
    pipeline = build_pipeline(CATALOG, NEW_BOOKS, after_year=2018, invalid=invalid)
    for book in islice(pipeline, 4):
        print(f"  {book.year}  {book.title} — {book.author}")

    print("\n=== Пошук книг автора «Коцюбинський» (lazy) ===")
    for line in to_short_view(build_pipeline(CATALOG, author="Коцюбинський")):
        print(" ", line)

    print("\n=== Фільтрація: автор «Франко», рік > 2015 ===")
    for book in build_pipeline(CATALOG, author="франко", after_year=2015):
        print(f"  {book}")

    print("\n=== Streaming aggregation (два файли через chain) ===")
    invalid.clear()
    stats = calculate_statistics(build_pipeline(CATALOG, NEW_BOOKS, invalid=invalid))
    print(f"  Коректних книг: {stats.count}, авторів: {len(stats.authors)}")
    print(f"  Streaming average сторінок: {stats.average_pages:.2f}")
    if stats.largest:
        print(f"  Найбільша книга: {stats.largest.title} ({stats.largest.pages} с.)")
    print(f"  Пропущено некоректних записів: {sum(invalid.values())} {dict(invalid)}")

    total = sum(book.pages for book in build_pipeline(CATALOG))  # generator expression
    print(f"  Загальна кількість сторінок (generator expression): {total}")

    averages = islice(running_average_pages(build_pipeline(CATALOG)), 5)
    print("  Накопичувальне середнє (accumulate), перші 5:",
          [round(value, 1) for value in averages])

    print("\n=== Batch processing (batch_size=5) ===")
    pipeline = build_pipeline(CATALOG, NEW_BOOKS)
    for number, batch in enumerate(batched(pipeline, 5), start=1):
        pages = sum(book.pages for book in batch)
        print(f"  batch {number}: книг — {len(batch)}, сторінок — {pages}")

    print("\n=== Нескінченний потік: count() + islice ===")
    print(" ", list(islice(count(start=1), 10)))


def main() -> None:
    demo_iterators()
    demo_pipeline()


if __name__ == "__main__":
    main()
