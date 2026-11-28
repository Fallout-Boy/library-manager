"""Тести ЛР9: оптимізовані реалізації дають той самий результат, що й baseline."""

from pathlib import Path

import numpy as np
import pytest

from book_catalog.models import Book
from book_catalog.performance.analytics import (
    author_statistics_python,
    average_pages,
    catalog_report,
    filter_by_year,
    fuzzy_search_by_author,
    generate_catalog,
    largest_book,
    levenshtein,
    normalize_author,
    page_statistics_python,
    search_by_author,
    split_into_chunks,
    stats_equal,
)
from book_catalog.performance.caching import CachedBookCatalog
from book_catalog.performance.parallel import (
    author_statistics_manual_threads,
    author_statistics_multiprocessing,
    author_statistics_processes,
    author_statistics_sequential,
    author_statistics_threads,
    count_processed,
    fuzzy_search_processes,
    fuzzy_search_threads,
    load_files_sequential,
    load_files_threads,
    save_catalog_parts,
)
from book_catalog.performance.vectorized import (
    author_statistics_numpy,
    filter_by_year_mask,
    largest_book_index,
    page_statistics_numpy,
    to_arrays,
)


@pytest.fixture(scope="module")
def books() -> list[Book]:
    return generate_catalog(3_000)


def test_generate_catalog_is_deterministic() -> None:
    assert generate_catalog(50, seed=7) == generate_catalog(50, seed=7)
    assert generate_catalog(50, seed=7) != generate_catalog(50, seed=8)


def test_normalize_author_ignores_case_and_spaces() -> None:
    assert normalize_author("  ТАРАС   Шевченко ") == "тарас шевченко"


@pytest.mark.parametrize(
    ("first", "second", "distance"),
    [
        ("шевченко", "шевченко", 0),
        ("шевчено", "шевченко", 1),
        ("франко", "франка", 1),
        ("", "сад", 3),
    ],
    ids=["equal", "missing-letter", "replace-letter", "empty-string"],
)
def test_levenshtein(first: str, second: str, distance: int) -> None:
    assert levenshtein(first, second) == distance


def test_baseline_operations() -> None:
    catalog = [
        Book("1", "Кобзар", "Тарас Шевченко", 1840, 704),
        Book("2", "Захар Беркут", "Іван Франко", 1883, 224),
        Book("3", "Гайдамаки", " ТАРАС ШЕВЧЕНКО", 1841, 128),
    ]
    assert [b.isbn for b in search_by_author(catalog, "шевченко")] == ["1", "3"]
    assert [b.isbn for b in fuzzy_search_by_author(catalog, "франк")] == ["2"]
    assert [b.isbn for b in filter_by_year(catalog, 1841, 1900)] == ["2", "3"]
    assert largest_book(catalog) == catalog[0]
    assert average_pages(catalog) == pytest.approx((704 + 224 + 128) / 3)
    stats = author_statistics_python(catalog)["тарас шевченко"]
    assert (stats.books, stats.total_pages, stats.minimum, stats.maximum) == (2, 832, 128, 704)
    assert stats.std == pytest.approx(288.0)


def test_empty_catalog() -> None:
    assert largest_book([]) is None
    assert average_pages([]) == 0.0
    assert page_statistics_python([]).count == 0
    assert page_statistics_numpy(np.array([], dtype=np.int64)).count == 0


def test_numpy_page_statistics_match_python(books: list[Book]) -> None:
    python_result = page_statistics_python([book.pages for book in books])
    numpy_result = page_statistics_numpy(to_arrays(books).pages)
    assert numpy_result.average == pytest.approx(python_result.average)
    assert numpy_result.std == pytest.approx(python_result.std)
    assert (numpy_result.minimum, numpy_result.maximum) == (python_result.minimum, python_result.maximum)


def test_numpy_filters_and_largest(books: list[Book]) -> None:
    arrays = to_arrays(books)
    assert int(filter_by_year_mask(arrays, 1990, 2026).sum()) == len(filter_by_year(books, 1990, 2026))
    assert books[largest_book_index(arrays)].pages == max(book.pages for book in books)


@pytest.mark.parametrize(
    "implementation",
    [
        author_statistics_sequential,
        lambda books: author_statistics_threads(books, workers=3),
        lambda books: author_statistics_manual_threads(books, workers=3),
        lambda books: author_statistics_numpy(to_arrays(books)),
    ],
    ids=["sequential-map-reduce", "thread-pool", "threads-with-lock", "numpy"],
)
def test_author_statistics_match_baseline(books: list[Book], implementation) -> None:  # type: ignore[no-untyped-def]
    assert stats_equal(author_statistics_python(books), implementation(books))


def test_process_implementations_match_baseline(books: list[Book]) -> None:
    baseline = author_statistics_python(books)
    assert stats_equal(baseline, author_statistics_processes(books, workers=2))
    assert stats_equal(baseline, author_statistics_multiprocessing(books, workers=2))


def test_parallel_fuzzy_search_keeps_order(books: list[Book]) -> None:
    expected = [book.isbn for book in fuzzy_search_by_author(books, "шевчено")]
    assert expected
    assert [book.isbn for book in fuzzy_search_threads(books, "шевчено", workers=3)] == expected
    assert [book.isbn for book in fuzzy_search_processes(books, "шевчено", workers=2)] == expected


def test_split_into_chunks_covers_all_items() -> None:
    chunks = split_into_chunks(list(range(10)), 3)
    assert [item for chunk in chunks for item in chunk] == list(range(10))
    assert len(chunks) == 3


def test_lock_prevents_lost_updates() -> None:
    assert count_processed(threads=4, increments=200, use_lock=True) == 800


def test_parallel_file_loading_matches_sequential(books: list[Book], tmp_path: Path) -> None:
    paths = save_catalog_parts(books, tmp_path, parts=4)
    assert {path.suffix for path in paths} == {".json", ".csv"}
    sequential = load_files_sequential(paths)
    assert sequential == books
    assert load_files_threads(paths, workers=4) == sequential


def test_cache_hit_and_miss(books: list[Book]) -> None:
    catalog = CachedBookCatalog(books)
    first = catalog.author_statistics("Тарас Шевченко")
    second = catalog.author_statistics("  тарас шевченко ")  # той самий cache key
    assert first is second
    info = catalog.cache_info()
    assert (info.hits, info.misses) == (1, 1)


def test_cache_invalidation_after_add_and_update(books: list[Book]) -> None:
    catalog = CachedBookCatalog(books)
    before = catalog.author_statistics("Тарас Шевченко")
    assert before is not None
    catalog.add_book(Book("9789660000000", "Нова книга", "Тарас Шевченко", 2026, 5_000))
    after_add = catalog.author_statistics("Тарас Шевченко")
    assert after_add is not None and after_add.books == before.books + 1 and after_add.maximum == 5_000

    catalog.update_pages("9789660000000", 10)
    after_update = catalog.author_statistics("Тарас Шевченко")
    assert after_update == catalog.author_statistics_uncached("Тарас Шевченко")
    assert catalog.version == 2
    with pytest.raises(KeyError):
        catalog.update_pages("missing", 1)


def test_unknown_author_statistics_is_none(books: list[Book]) -> None:
    assert CachedBookCatalog(books).author_statistics("Невідомий Автор") is None


def test_catalog_report_contains_all_operations() -> None:
    report = catalog_report(generate_catalog(500))
    assert set(report) == {
        "found_by_author",
        "found_fuzzy",
        "filtered_by_year",
        "average_pages",
        "largest_book",
        "page_statistics",
        "author_statistics",
    }
