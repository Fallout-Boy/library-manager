"""Експерименти ЛР9: baseline vs threads vs processes vs NumPy vs caching.

Запуск із кореня проєкту:
    python benchmarks/run_benchmarks.py            # повний набір (10k, 100k, 300k книг)
    python benchmarks/run_benchmarks.py --quick    # швидка перевірка
Результати: benchmarks/results/*.csv
"""

from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path
from time import perf_counter

from framework import Measurement, measure, peak_memory_mb, print_table, save_csv, speedup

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
    author_statistics_processes,
    author_statistics_threads,
    fuzzy_search_processes,
    fuzzy_search_threads,
    load_files_sequential,
    load_files_threads,
    save_catalog_parts,
)
from book_catalog.performance.vectorized import (
    author_statistics_numpy,
    page_statistics_numpy,
    to_arrays,
)

RESULTS = Path(__file__).parent / "results"
QUERY = "шевчено"  # запит з помилкою


def numpy_with_conversion(books: list[Book]) -> object:
    """NumPy-версія разом із вартістю перетворення list[Book] -> масиви."""
    return author_statistics_numpy(to_arrays(books))


def with_speedup(rows: list[Measurement]) -> list[Measurement]:
    """Speedup відносно першого рядка (baseline) кожного dataset."""
    baselines: dict[object, float] = {}
    for row in rows:
        key = (row.experiment, row.dataset)
        baselines.setdefault(key, row.mean)
        row.speedup = speedup(baselines[key], row.mean)
    return rows


def author_statistics_experiment(sizes: list[int], repeats: int, workers: int) -> list[Measurement]:
    rows = []
    for size in sizes:
        books = generate_catalog(size)
        runs, baseline = measure(author_statistics_python, books, repeats=repeats)
        rows.append(
            Measurement(
                "author_statistics",
                size,
                "Sequential (Python loops)",
                1,
                runs,
                peak_memory_mb(author_statistics_python, books),
            )
        )
        runs, result = measure(author_statistics_threads, books, workers, repeats=repeats)
        assert stats_equal(baseline, result)
        rows.append(
            Measurement(
                "author_statistics",
                size,
                "ThreadPoolExecutor",
                workers,
                runs,
                peak_memory_mb(author_statistics_threads, books, workers),
            )
        )
        runs, result = measure(author_statistics_processes, books, workers, repeats=repeats)
        assert stats_equal(baseline, result)
        rows.append(
            Measurement(
                "author_statistics",
                size,
                "ProcessPoolExecutor",
                workers,
                runs,
                peak_memory_mb(author_statistics_processes, books, workers),
            )
        )
        arrays = to_arrays(books)
        runs, result = measure(author_statistics_numpy, arrays, repeats=repeats)
        assert stats_equal(baseline, result)
        rows.append(
            Measurement(
                "author_statistics",
                size,
                "NumPy (готові масиви)",
                "–",
                runs,
                peak_memory_mb(author_statistics_numpy, arrays),
            )
        )
        runs, _ = measure(numpy_with_conversion, books, repeats=repeats)
        rows.append(
            Measurement(
                "author_statistics",
                size,
                "NumPy + to_arrays()",
                "–",
                runs,
                peak_memory_mb(numpy_with_conversion, books),
            )
        )
    return with_speedup(rows)


def fuzzy_search_experiment(sizes: list[int], repeats: int, workers: int) -> list[Measurement]:
    rows = []
    for size in sizes:
        books = generate_catalog(size)
        runs, baseline = measure(fuzzy_search_by_author, books, QUERY, repeats=repeats, warmup=False)
        expected = [book.isbn for book in baseline]
        rows.append(Measurement("fuzzy_search", size, "Sequential (Python loops)", 1, runs))
        runs, result = measure(fuzzy_search_threads, books, QUERY, 2, workers, repeats=repeats, warmup=False)
        assert [book.isbn for book in result] == expected
        rows.append(Measurement("fuzzy_search", size, "ThreadPoolExecutor", workers, runs))
        runs, result = measure(
            fuzzy_search_processes, books, QUERY, 2, workers, repeats=repeats, warmup=False
        )
        assert [book.isbn for book in result] == expected
        rows.append(Measurement("fuzzy_search", size, "ProcessPoolExecutor", workers, runs))
    return with_speedup(rows)


def workers_experiment(size: int, repeats: int) -> list[Measurement]:
    books = generate_catalog(size)
    rows = []
    for name, threads, processes in (
        (
            "fuzzy_search",
            lambda w: fuzzy_search_threads(books, QUERY, 2, w),
            lambda w: fuzzy_search_processes(books, QUERY, 2, w),
        ),
        (
            "author_statistics",
            lambda w: author_statistics_threads(books, w),
            lambda w: author_statistics_processes(books, w),
        ),
    ):
        warmup = name == "author_statistics"
        sequential = fuzzy_search_by_author if name == "fuzzy_search" else author_statistics_python
        args = (books, QUERY) if name == "fuzzy_search" else (books,)
        runs, _ = measure(sequential, *args, repeats=repeats, warmup=warmup)
        base = Measurement(f"workers_{name}", size, "Sequential", 1, runs)
        rows.append(base)
        for workers in (1, 2, 4, 8):
            for method, function in (("ThreadPoolExecutor", threads), ("ProcessPoolExecutor", processes)):
                runs, _ = measure(function, workers, repeats=repeats, warmup=warmup)
                row = Measurement(f"workers_{name}", size, method, workers, runs)
                row.speedup = speedup(base.mean, row.mean)
                rows.append(row)
    return rows


def page_statistics_experiment(sizes: list[int], repeats: int) -> list[Measurement]:
    rows = []
    for size in sizes:
        books = generate_catalog(size)
        pages_list = [book.pages for book in books]
        pages_array = to_arrays(books).pages
        runs, python_result = measure(page_statistics_python, pages_list, repeats=repeats)
        rows.append(Measurement("page_statistics", size, "Python list + loops", 1, runs))
        runs, numpy_result = measure(page_statistics_numpy, pages_array, repeats=repeats)
        assert abs(python_result.average - numpy_result.average) < 1e-9
        assert abs(python_result.std - numpy_result.std) < 1e-9
        rows.append(Measurement("page_statistics", size, "NumPy array", "–", runs))
    return with_speedup(rows)


def io_experiment(size: int, repeats: int) -> list[Measurement]:
    books = generate_catalog(size)
    rows = []
    with tempfile.TemporaryDirectory() as directory:
        paths = save_catalog_parts(books, Path(directory), parts=8)
        for latency in (0.0, 0.05):
            label = "диск" if latency == 0 else "диск+50ms"
            runs, sequential = measure(load_files_sequential, paths, latency, repeats=repeats)
            assert len(sequential) == size
            rows.append(Measurement("io_read_8_files", label, "Sequential", 1, runs))
            for workers in (2, 4, 8):
                runs, parallel = measure(load_files_threads, paths, workers, latency, repeats=repeats)
                assert [b.isbn for b in parallel] == [b.isbn for b in sequential]
                rows.append(Measurement("io_read_8_files", label, "ThreadPoolExecutor", workers, runs))
    return with_speedup(rows)


def caching_experiment(size: int, repeats: int) -> list[Measurement]:
    catalog = CachedBookCatalog(generate_catalog(size))
    author = "Тарас Шевченко"
    cold = []
    for _ in range(repeats):  # cold cache: після кожної зміни каталогу
        catalog.add_book(Book(f"97900000{len(catalog):05d}", "Нова", "Іван Франко", 2026, 100))
        start = perf_counter()
        catalog.author_statistics(author)
        cold.append(perf_counter() - start)
    warm = []
    for _ in range(repeats):  # warm cache: повторні виклики без змін
        start = perf_counter()
        catalog.author_statistics(author)
        warm.append(perf_counter() - start)
    info = catalog.cache_info()
    rows = [
        Measurement("caching", size, "cold cache (miss)", "–", cold),
        Measurement("caching", size, "warm cache (hit)", "–", warm),
    ]
    rows[1].extra = {"hits": info.hits, "misses": info.misses}
    print(f"cache_info після warm-викликів: {info}")
    return with_speedup(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    sizes = [2_000, 10_000, 20_000] if args.quick else [10_000, 100_000, 300_000]
    repeats = 2 if args.quick else 5
    workers = 4
    print(f"CPU count: {os.cpu_count()}; repeats: {repeats}; dataset sizes: {sizes}")

    experiments = {
        "author_statistics": lambda: author_statistics_experiment(sizes, repeats, workers),
        "fuzzy_search": lambda: fuzzy_search_experiment(sizes, repeats, workers),
        "page_statistics": lambda: page_statistics_experiment(sizes, repeats),
        "workers_scaling": lambda: workers_experiment(sizes[-1], 3 if not args.quick else 1),
        "io_read": lambda: io_experiment(sizes[-1], repeats),
        "caching": lambda: caching_experiment(sizes[-1], repeats),
    }
    for name, experiment in experiments.items():
        print(f"\n=== {name} ===")
        rows = experiment()
        print_table(rows)
        save_csv(rows, RESULTS / f"{name}.csv")
    print(f"\nCSV збережено у {RESULTS}")


if __name__ == "__main__":
    main()
