"""Benchmark: пошук книги за ISBN у list (O(n)) та у dict-index (O(1)).

Запуск: python -m book_catalog.processing.benchmark
"""

import random
from time import perf_counter

from book_catalog.processing.processors import find_by_isbn_linear

SIZES: tuple[int, ...] = (1_000, 10_000, 100_000)
LOOKUPS = 500
SEED = 42


def generate_books(count: int) -> list[dict]:
    return [
        {
            "isbn": f"978{index:010d}",
            "title": f"Book {index}",
            "author": f"Author {index % 100}",
            "year": 1950 + index % 75,
            "pages": 50 + index % 950,
        }
        for index in range(count)
    ]


def benchmark(count: int) -> dict[str, float]:
    books = generate_books(count)
    rng = random.Random(SEED)
    targets = [rng.choice(books)["isbn"] for _ in range(LOOKUPS)]

    start = perf_counter()
    for isbn in targets:
        find_by_isbn_linear(books, isbn)
    list_time = (perf_counter() - start) / LOOKUPS

    start = perf_counter()
    index = {book["isbn"]: book for book in books}
    build_time = perf_counter() - start

    start = perf_counter()
    for isbn in targets:
        index.get(isbn)
    dict_time = (perf_counter() - start) / LOOKUPS

    isbn_set = set(index)
    start = perf_counter()
    for isbn in targets:
        _ = isbn in isbn_set
    set_time = (perf_counter() - start) / LOOKUPS

    return {
        "records": count,
        "list_search": list_time,
        "dict_search": dict_time,
        "set_membership": set_time,
        "dict_build": build_time,
    }


def main() -> None:
    print(f"Середній час одного пошуку ({LOOKUPS} пошуків випадкових ISBN)")
    print(
        f"{'Records':>9} | {'list search':>13} | {'dict search':>13} | "
        f"{'set in':>13} | {'dict build':>12} | {'speedup':>9}"
    )
    print("-" * 86)
    for count in SIZES:
        r = benchmark(count)
        speedup = r["list_search"] / r["dict_search"]
        print(
            f"{count:>9,} | {r['list_search'] * 1e6:>10.2f} µs | "
            f"{r['dict_search'] * 1e6:>10.3f} µs | {r['set_membership'] * 1e6:>10.3f} µs | "
            f"{r['dict_build'] * 1e3:>9.2f} ms | {speedup:>8.0f}x"
        )


if __name__ == "__main__":
    main()
