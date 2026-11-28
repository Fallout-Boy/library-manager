"""Демонстрація ЛР9: threading, race condition, multiprocessing, caching, перевірка правильності.

Запуск: python -m book_catalog.performance.main
"""

from __future__ import annotations

import os
import threading
from multiprocessing import Process, Queue
from time import perf_counter

from book_catalog.models import Book
from book_catalog.performance.analytics import (
    author_statistics_python,
    fuzzy_search_by_author,
    generate_catalog,
    page_statistics_python,
    stats_equal,
)
from book_catalog.performance.caching import CachedBookCatalog
from book_catalog.performance.parallel import (
    author_statistics_manual_threads,
    author_statistics_multiprocessing,
    author_statistics_processes,
    author_statistics_threads,
    count_processed,
    fuzzy_search_processes,
    fuzzy_search_threads,
)
from book_catalog.performance.vectorized import (
    author_statistics_numpy,
    page_statistics_numpy,
    to_arrays,
)

print_lock = threading.Lock()  # stdout — спільний ресурс для всіх потоків


def describe_book(book: Book) -> None:
    line = f"  [{threading.current_thread().name}] {book.short_info}"
    with print_lock:
        print(line)


def square_pages(pages: int, queue: Queue[str]) -> None:
    queue.put(f"process {os.getpid()}: {pages}² = {pages * pages}")


def main() -> None:
    print(f"CPU count: {os.cpu_count()}")
    books = generate_catalog(20_000)

    print("\n=== threading.Thread: start() / join() ===")
    threads = [
        threading.Thread(target=describe_book, args=(book,), name=f"worker-{i}")
        for i, book in enumerate(books[:3])
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    print("\n=== multiprocessing.Process ===")
    queue: Queue[str] = Queue()
    process = Process(target=square_pages, args=(books[0].pages, queue))
    process.start()
    print(f"  {queue.get()} (батьківський процес {os.getpid()})")
    process.join()

    print("\n=== Race condition: 8 потоків × 1000 інкрементів ===")
    expected = 8 * 1000
    for use_lock in (False, True):
        counted = count_processed(threads=8, increments=1000, use_lock=use_lock)
        label = "з Lock   " if use_lock else "без Lock "
        status = "OK" if counted == expected else f"втрачено {expected - counted}"
        print(f"  {label}: {counted:5} з {expected}  {status}")

    print("\n=== Перевірка правильності всіх реалізацій (20 000 книг) ===")
    baseline = author_statistics_python(books)
    arrays = to_arrays(books)
    checks = {
        "ThreadPoolExecutor": author_statistics_threads(books, 4),
        "threading.Thread + Lock": author_statistics_manual_threads(books, 4),
        "ProcessPoolExecutor": author_statistics_processes(books, 2),
        "multiprocessing.Process": author_statistics_multiprocessing(books, 2),
        "NumPy": author_statistics_numpy(arrays),
    }
    for name, result in checks.items():
        print(f"  author statistics, {name:24} == baseline: {stats_equal(baseline, result)}")
    page_python = page_statistics_python([book.pages for book in books])
    page_numpy = page_statistics_numpy(arrays.pages)
    print(
        f"  page statistics NumPy: average {page_numpy.average:.6f} vs {page_python.average:.6f}, "
        f"std {page_numpy.std:.6f} vs {page_python.std:.6f}"
    )
    fuzzy = [book.isbn for book in fuzzy_search_by_author(books, "шевчено")]
    print(
        f"  fuzzy search: {len(fuzzy)} книг; threads однакові: "
        f"{[b.isbn for b in fuzzy_search_threads(books, 'шевчено')] == fuzzy}; processes однакові: "
        f"{[b.isbn for b in fuzzy_search_processes(books, 'шевчено', workers=2)] == fuzzy}"
    )

    print("\n=== Caching статистики автора + invalidation (300 000 книг) ===")
    catalog = CachedBookCatalog(generate_catalog(300_000))
    author = "Тарас Шевченко"
    for label in ("1-й виклик (cold)", "2-й виклик (warm)", "3-й виклик (warm)"):
        start = perf_counter()
        stats = catalog.author_statistics(author)
        elapsed = perf_counter() - start
        assert stats is not None
        print(
            f"  {label}: {elapsed * 1000:9.3f} ms  books={stats.books} avg={stats.average_pages:.2f}  "
            f"{catalog.cache_info()}"
        )
    catalog.add_book(Book("9789660000000", "Нова книга", author, 2026, 5_000))
    print(f"  add_book() -> version {catalog.version}, {catalog.cache_info()}")
    start = perf_counter()
    stats = catalog.author_statistics(author)
    elapsed = perf_counter() - start
    assert stats is not None
    print(
        f"  після зміни: {elapsed * 1000:9.3f} ms  books={stats.books} avg={stats.average_pages:.2f} "
        f"max={stats.maximum}  (кеш перераховано)"
    )
    fresh = catalog.author_statistics_uncached(author)
    print(f"  кеш актуальний: {stats == fresh}")


if __name__ == "__main__":
    main()
