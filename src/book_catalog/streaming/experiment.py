"""Експеримент: eager vs lazy обробка каталогу книг.

Запуск: python -m book_catalog.streaming.experiment
"""

import csv
import json
import tracemalloc
from collections.abc import Callable
from pathlib import Path
from time import perf_counter
from typing import Any

from book_catalog.streaming.analytics import CatalogStatistics, calculate_statistics
from book_catalog.streaming.filters import find_first, parse_book
from book_catalog.streaming.generate_data import generate_test_file
from book_catalog.streaming.models import BookRecord
from book_catalog.streaming.pipeline import build_pipeline
from book_catalog.streaming.transformations import normalize_books

DATA_DIR = Path("data/generated")
SIZES = (10_000, 100_000, 500_000)
AFTER_YEAR = 2000
REPEAT = 3


# ---------- eager implementation: кожен stage повністю матеріалізується ----------
def eager_books(path: Path, after_year: int) -> list[BookRecord]:
    with path.open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))  # увесь файл у пам'яті
    valid: list[BookRecord] = []
    for row in rows:
        try:
            valid.append(parse_book(row))
        except (ValueError, TypeError):
            pass
    normalized = list(normalize_books(valid))
    return [book for book in normalized if book.year > after_year]


def eager_statistics(path: Path) -> CatalogStatistics:
    return calculate_statistics(eager_books(path, AFTER_YEAR))


# ---------- lazy implementation: записи проходять pipeline по одному ----------
def lazy_statistics(path: Path) -> CatalogStatistics:
    return calculate_statistics(build_pipeline(path, after_year=AFTER_YEAR))


def eager_first(path: Path) -> BookRecord:
    return eager_books(path, AFTER_YEAR)[0]


def lazy_first(path: Path) -> BookRecord:
    return next(build_pipeline(path, after_year=AFTER_YEAR))


# ---------- вимірювання ----------
def best_time(function: Callable[[Path], Any], path: Path) -> float:
    results = []
    for _ in range(REPEAT):
        start = perf_counter()
        function(path)
        results.append(perf_counter() - start)
    return min(results)


def peak_memory(function: Callable[[Path], Any], path: Path) -> float:
    """Пікове використання пам'яті (MB). Функція повністю споживає pipeline."""
    tracemalloc.start()
    function(path)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak / 1024 / 1024


def is_rare_book(book: BookRecord) -> bool:
    return book.pages > 1190 and book.year > 2020


def early_termination(path: Path) -> dict[str, Any]:
    start = perf_counter()
    lazy = find_first(build_pipeline(path), is_rare_book)
    lazy_time = perf_counter() - start

    start = perf_counter()
    eager = [book for book in eager_books(path, 0) if is_rare_book(book)][0]
    eager_time = perf_counter() - start
    assert lazy == eager
    return {"book": lazy._asdict(), "lazy_time": lazy_time, "eager_time": eager_time}


def main() -> None:
    results: list[dict[str, Any]] = []
    for size in SIZES:
        path = DATA_DIR / f"books_{size}.csv"
        if not path.exists():
            generate_test_file(path, size)
        eager_stats, lazy_stats = eager_statistics(path), lazy_statistics(path)
        assert eager_stats.count == lazy_stats.count
        row = {
            "records": size,
            "selected": lazy_stats.count,
            "eager_time": best_time(eager_statistics, path),
            "lazy_time": best_time(lazy_statistics, path),
            "eager_ttfr": best_time(eager_first, path),
            "lazy_ttfr": best_time(lazy_first, path),
            "eager_peak_mb": peak_memory(eager_statistics, path),
            "lazy_peak_mb": peak_memory(lazy_statistics, path),
        }
        results.append(row)

    print(f"Eager vs lazy: статистика книг, виданих після {AFTER_YEAR} р. (найкращий з {REPEAT} запусків)")
    print(
        f"{'Records':>8} | {'Eager time':>10} | {'Lazy time':>10} | {'Eager TTFR':>11} | "
        f"{'Lazy TTFR':>10} | {'Eager peak':>10} | {'Lazy peak':>10}"
    )
    print("-" * 88)
    for r in results:
        print(
            f"{r['records']:>8,} | {r['eager_time']:>8.3f} s | {r['lazy_time']:>8.3f} s | "
            f"{r['eager_ttfr']:>9.3f} s | {r['lazy_ttfr'] * 1000:>7.3f} ms | "
            f"{r['eager_peak_mb']:>7.1f} MB | {r['lazy_peak_mb']:>7.3f} MB"
        )

    big = DATA_DIR / "books_1000000.csv"
    if not big.exists():
        generate_test_file(big, 1_000_000)
    early = early_termination(big)
    print("\nEarly termination (1 000 000 records): перша книга з pages > 1190 і year > 2020")
    print(f"  знайдено: {early['book']}")
    print(f"  lazy find_first: {early['lazy_time'] * 1000:.2f} ms")
    print(f"  eager filter + [0]: {early['eager_time']:.3f} s")
    print(f"  прискорення: {early['eager_time'] / early['lazy_time']:.0f}x")

    out = DATA_DIR / "experiment_lab3.json"
    out.write_text(
        json.dumps({"sizes": results, "early": early}, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
