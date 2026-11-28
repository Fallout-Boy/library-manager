"""Unit tests: структури даних (ЛР2) та generators (ЛР3)."""

from collections import Counter
from collections.abc import Callable
from itertools import islice
from pathlib import Path

import pytest

from library_manager.processing import analytics, processors
from library_manager.processing.data import books as catalog
from library_manager.processing.decorators import operation_history
from library_manager.streaming.analytics import calculate_statistics, running_average_pages
from library_manager.streaming.batches import batched
from library_manager.streaming.iterators import BookShelf, PageCountdown
from library_manager.streaming.models import BookRecord
from library_manager.streaming.pipeline import build_pipeline
from library_manager.streaming.transformations import to_short_view


def test_group_and_count_by_author() -> None:
    groups = processors.group_by_author(catalog)
    counts = processors.count_books_by_author(catalog)
    assert len(groups["Іван Франко"]) == counts["Іван Франко"] == 2


def test_isbn_index_and_args_lookup() -> None:
    index = processors.create_isbn_index(catalog)
    found = processors.get_books(index, "9789660315105", "0000000000000")
    assert [b["title"] for b in found] == ["Кобзар"]
    assert processors.find_by_isbn_linear(catalog, "0000000000000") is None


def test_closures_remember_parameters() -> None:
    is_large = analytics.create_min_pages_filter(500)
    is_recent = analytics.create_year_filter(2021, 2022)
    result = [b["title"] for b in catalog if is_large(b) and is_recent(b)]
    assert sorted(result) == ["Fluent Python", "Python All-in-One"]


def test_kwargs_record_requires_all_fields() -> None:
    with pytest.raises(ValueError, match="pages"):
        analytics.create_book_record(isbn="1", title="T", author="A", year=2020)


def test_decorators_keep_name_and_history(capsys: pytest.CaptureFixture[str]) -> None:
    value = analytics.calculate_average_pages(catalog)

    assert value == pytest.approx(397.33, abs=0.01)
    assert analytics.calculate_average_pages.__name__ == "calculate_average_pages"
    assert operation_history[-1] == "calculate_average_pages"
    assert "[measure_time] calculate_average_pages" in capsys.readouterr().out


def test_sort_and_year_range() -> None:
    assert analytics.sort_books(catalog)[0]["pages"] == 1012
    assert analytics.get_year_range(catalog) == (2016, 2022)
    assert analytics.calculate_average_values() == 0.0


@pytest.mark.parametrize(("size", "expected"), [(1, [1, 1, 1, 1, 1]), (2, [2, 2, 1]), (5, [5]), (10, [5])])
def test_batched_sizes(size: int, expected: list[int]) -> None:
    assert [len(batch) for batch in batched(range(5), size)] == expected


def test_batched_rejects_zero() -> None:
    with pytest.raises(ValueError):
        list(batched([1, 2], 0))


def test_custom_iterators() -> None:
    shelf = BookShelf([BookRecord("1", "A", "X", 2000, 10)])
    assert list(shelf) == list(shelf)  # iterable можна обходити повторно
    countdown = PageCountdown(3)
    assert list(countdown) == [3, 2, 1]
    assert list(countdown) == []  # iterator одноразовий


def test_pipeline_skips_invalid_and_filters(write_csv: Callable[..., Path]) -> None:
    path = write_csv(
        "9789660315105,Кобзар,Тарас  Шевченко,2019,704\n"
        "\n"
        "12345,Broken,Author,2020,100\n"
        "9786175850237,Захар Беркут,Іван Франко,2018,224\n"
    )
    invalid: Counter[str] = Counter()
    books = list(build_pipeline(path, after_year=2018, invalid=invalid))

    assert [b.author for b in books] == ["Тарас Шевченко"]  # пробіли нормалізовано
    assert invalid == {"invalid isbn": 1}


def test_streaming_statistics_and_running_average() -> None:
    records = [BookRecord("1", "A", "X", 2000, 100), BookRecord("2", "B", "Y", 2001, 300)]
    stats = calculate_statistics(records)
    assert stats.average_pages == pytest.approx(200.0)
    assert stats.largest == records[1]
    assert list(running_average_pages(records)) == [100.0, 200.0]
    assert next(to_short_view(iter(records))).startswith("A — X")
    assert list(islice(running_average_pages(iter([])), 1)) == []
