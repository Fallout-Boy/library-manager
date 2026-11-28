"""Профілювання часу (cProfile) і пам'яті (tracemalloc) каталогу книг.

Запуск:
    python -m book_catalog.performance.profiling cpu --size 300000
    python -m book_catalog.performance.profiling memory --size 300000
"""

from __future__ import annotations

import argparse
import cProfile
import pstats
import tracemalloc
from pathlib import Path

from book_catalog.performance.analytics import catalog_report, generate_catalog
from book_catalog.performance.vectorized import to_arrays

MB = 1024 * 1024


def profile_cpu(size: int, output: Path | None = None) -> pstats.Stats:
    books = generate_catalog(size)
    profiler = cProfile.Profile()
    profiler.enable()
    catalog_report(books)
    profiler.disable()
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        profiler.dump_stats(output)

    statistics = pstats.Stats(profiler)
    statistics.strip_dirs().sort_stats("cumulative").print_stats(14)
    print_bottleneck_share(statistics)
    return statistics


def print_bottleneck_share(statistics: pstats.Stats) -> None:
    """Частка кожної операції звіту в загальному часі (cumtime / total)."""
    raw = statistics.stats  # type: ignore[attr-defined]
    total = next(cum for (_, _, name), (_, _, _, cum, _) in raw.items() if name == "catalog_report")
    operations = (
        "fuzzy_search_by_author",
        "author_statistics_python",
        "search_by_author",
        "page_statistics_python",
        "filter_by_year",
        "largest_book",
        "average_pages",
    )
    print(f"Загальний час catalog_report: {total:.3f} s")
    for (_, _, name), (_, ncalls, _, cumtime, _) in raw.items():
        if name in operations and ncalls == 1:
            print(f"  {name:26} {cumtime:7.3f} s  {cumtime / total:6.1%}")


def profile_memory(size: int) -> None:
    tracemalloc.start()
    books = generate_catalog(size)
    current, peak = tracemalloc.get_traced_memory()
    print(f"generate_catalog({size}): current {current / MB:.2f} MB, peak {peak / MB:.2f} MB")
    snapshot = tracemalloc.take_snapshot()

    tracemalloc.reset_peak()
    before, _ = tracemalloc.get_traced_memory()
    catalog_report(books)
    _, peak = tracemalloc.get_traced_memory()
    print(f"catalog_report: додатковий peak {(peak - before) / MB:.2f} MB")

    tracemalloc.reset_peak()
    before, _ = tracemalloc.get_traced_memory()
    pages_list = [book.pages for book in books]
    after_list, _ = tracemalloc.get_traced_memory()
    arrays = to_arrays(books)
    after_arrays, peak = tracemalloc.get_traced_memory()
    print(
        f"list[int] сторінок: {(after_list - before) / MB:.2f} MB; "
        f"numpy int64 pages: {arrays.pages.nbytes / MB:.2f} MB; "
        f"усі масиви CatalogArrays: {(after_arrays - after_list) / MB:.2f} MB"
    )
    del pages_list

    print("\nTop-5 рядків за обсягом пам'яті (після generate_catalog):")
    for statistic in snapshot.statistics("lineno")[:5]:
        print(f"  {statistic}")
    tracemalloc.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Профілювання каталогу книг (ЛР9)")
    parser.add_argument("mode", choices=("cpu", "memory"))
    parser.add_argument("--size", type=int, default=300_000)
    parser.add_argument("--output", type=Path, default=Path("benchmarks/results/catalog_report.prof"))
    args = parser.parse_args()
    if args.mode == "cpu":
        profile_cpu(args.size, args.output)
    else:
        profile_memory(args.size)


if __name__ == "__main__":
    main()
