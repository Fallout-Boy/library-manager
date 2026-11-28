"""Baseline-аналітика великого каталогу книг на чистому Python (ЛР9).

Використовується модель книги з ЛР1: назва, автор, рік видання, кількість сторінок.
Усі функції — послідовні Python-цикли; саме з ними порівнюються оптимізовані версії.
"""

from __future__ import annotations

import math
import random
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import TypeVar

from book_catalog.models import Book

FIRST_NAMES = (
    "Тарас",
    "Іван",
    "Леся",
    "Михайло",
    "Ольга",
    "Василь",
    "Марко",
    "Ліна",
    "Григорій",
    "Оксана",
    "Юрій",
    "Валерій",
    "Ірина",
    "Сергій",
    "Андрій",
)
LAST_NAMES = (
    "Шевченко",
    "Франко",
    "Українка",
    "Коцюбинський",
    "Кобилянська",
    "Стефаник",
    "Вовчок",
    "Костенко",
    "Сковорода",
    "Забужко",
    "Андрухович",
    "Шевчук",
    "Жадан",
    "Винничук",
    "Кокотюха",
    "Дашвар",
    "Курков",
    "Підмогильний",
)
T = TypeVar("T")
TITLE_WORDS = (
    "Тіні",
    "Сад",
    "Місто",
    "Ліс",
    "Пісня",
    "Дорога",
    "Сонце",
    "Ніч",
    "Море",
    "Камінь",
    "Вогонь",
    "Час",
    "Дім",
    "Вітер",
    "Слово",
    "Небо",
)


@dataclass(frozen=True, slots=True)
class PageStatistics:
    count: int
    average: float
    minimum: int
    maximum: int
    std: float


@dataclass(frozen=True, slots=True)
class AuthorStats:
    author: str
    books: int
    total_pages: int
    average_pages: float
    minimum: int
    maximum: int
    std: float


AUTHORS = tuple(f"{first} {last}" for last in LAST_NAMES for first in FIRST_NAMES)  # 270 авторів


def generate_catalog(count: int, seed: int = 42) -> list[Book]:
    """Детермінований тестовий каталог: однаковий seed -> однакові дані."""
    rng = random.Random(seed)
    books = []
    for index in range(count):
        title = f"{rng.choice(TITLE_WORDS)} {rng.choice(TITLE_WORDS).lower()} {index}"
        # автор може бути записаний з різним регістром і зайвими пробілами (як у реальних імпортах)
        author = rng.choice(AUTHORS)
        if index % 7 == 0:
            author = f"  {author.upper()} "
        books.append(
            Book(
                isbn=f"978{index:010d}",
                title=title,
                author=author,
                year=rng.randint(1800, 2026),
                pages=rng.randint(24, 1_200),
            )
        )
    return books


def normalize_author(name: str) -> str:
    """Ключ групування: без зайвих пробілів і без урахування регістру."""
    return " ".join(name.split()).casefold()


# ---------------- базові можливості (ЛР1) у baseline-реалізації ----------------
def search_by_author(books: Iterable[Book], query: str) -> list[Book]:
    needle = normalize_author(query)
    return [book for book in books if needle in normalize_author(book.author)]


def levenshtein(first: str, second: str) -> int:
    """Відстань редагування (кількість вставок, видалень і замін символів)."""
    if len(first) < len(second):
        first, second = second, first
    previous = list(range(len(second) + 1))
    for row, left in enumerate(first, start=1):
        current = [row]
        for column, right in enumerate(second, start=1):
            current.append(
                min(previous[column] + 1, current[column - 1] + 1, previous[column - 1] + (left != right))
            )
        previous = current
    return previous[-1]


def matches_fuzzy(author: str, needle: str, max_distance: int) -> bool:
    return any(levenshtein(needle, token) <= max_distance for token in normalize_author(author).split())


def fuzzy_search_by_author(books: Iterable[Book], query: str, max_distance: int = 2) -> list[Book]:
    """Пошук за автором з урахуванням помилок у запиті («шевчено» -> Шевченко). CPU-bound."""
    needle = normalize_author(query)
    return [book for book in books if matches_fuzzy(book.author, needle, max_distance)]


def filter_by_year(books: Iterable[Book], year_from: int, year_to: int) -> list[Book]:
    return [book for book in books if year_from <= book.year <= year_to]


def largest_book(books: Sequence[Book]) -> Book | None:
    largest: Book | None = None
    for book in books:
        if largest is None or book.pages > largest.pages:
            largest = book
    return largest


def average_pages(books: Sequence[Book]) -> float:
    total = 0
    for book in books:
        total += book.pages
    return total / len(books) if books else 0.0


def page_statistics_python(pages: Sequence[int]) -> PageStatistics:
    """Числова статистика сторінок: Python-цикли (baseline для NumPy)."""
    count = len(pages)
    if count == 0:
        return PageStatistics(0, 0.0, 0, 0, 0.0)
    total = 0
    minimum = maximum = pages[0]
    for value in pages:
        total += value
        if value < minimum:
            minimum = value
        if value > maximum:
            maximum = value
    average = total / count
    variance = 0.0
    for value in pages:
        variance += (value - average) ** 2
    return PageStatistics(count, average, minimum, maximum, math.sqrt(variance / count))


def group_by_author(books: Iterable[Book]) -> dict[str, list[Book]]:
    groups: dict[str, list[Book]] = {}
    for book in books:
        groups.setdefault(normalize_author(book.author), []).append(book)
    return groups


def author_statistics_python(books: Iterable[Book]) -> dict[str, AuthorStats]:
    """Baseline статистики авторів: групування + статистика сторінок кожної групи."""
    result: dict[str, AuthorStats] = {}
    for key, group in group_by_author(books).items():
        stats = page_statistics_python([book.pages for book in group])
        result[key] = AuthorStats(
            key,
            stats.count,
            sum(book.pages for book in group),
            stats.average,
            stats.minimum,
            stats.maximum,
            stats.std,
        )
    return result


def catalog_report(
    books: Sequence[Book], author: str = "шевченко", year_from: int = 1990, year_to: int = 2026
) -> dict[str, object]:
    """Типовий звіт каталогу: усі операції, які профілюються в ЛР9."""
    return {
        "found_by_author": len(search_by_author(books, author)),
        "found_fuzzy": len(fuzzy_search_by_author(books, author[:-1])),
        "filtered_by_year": len(filter_by_year(books, year_from, year_to)),
        "average_pages": average_pages(books),
        "largest_book": largest_book(books),
        "page_statistics": page_statistics_python([book.pages for book in books]),
        "author_statistics": author_statistics_python(books),
    }


# ---------------- map/reduce-частини для паралельних версій ----------------
Aggregate = list[float]  # [count, sum, sum_of_squares, minimum, maximum]


def partial_author_aggregates(records: Sequence[tuple[str, int]]) -> dict[str, Aggregate]:
    """Map: часткові агрегати для частини каталогу (count, sum, sumsq, min, max)."""
    partial: dict[str, Aggregate] = {}
    for author, pages in records:
        key = normalize_author(author)
        aggregate = partial.get(key)
        if aggregate is None:
            partial[key] = [1, pages, pages * pages, pages, pages]
        else:
            aggregate[0] += 1
            aggregate[1] += pages
            aggregate[2] += pages * pages
            if pages < aggregate[3]:
                aggregate[3] = pages
            if pages > aggregate[4]:
                aggregate[4] = pages
    return partial


def merge_aggregates(target: dict[str, Aggregate], partial: dict[str, Aggregate]) -> None:
    """Reduce: об'єднання часткових агрегатів."""
    for key, (count, total, squares, minimum, maximum) in partial.items():
        current = target.get(key)
        if current is None:
            target[key] = [count, total, squares, minimum, maximum]
        else:
            current[0] += count
            current[1] += total
            current[2] += squares
            current[3] = min(current[3], minimum)
            current[4] = max(current[4], maximum)


def finalize_aggregates(aggregates: dict[str, Aggregate]) -> dict[str, AuthorStats]:
    result = {}
    for key, (count, total, squares, minimum, maximum) in aggregates.items():
        average = total / count
        variance = max(squares / count - average * average, 0.0)
        result[key] = AuthorStats(
            key, int(count), int(total), average, int(minimum), int(maximum), math.sqrt(variance)
        )
    return result


def to_records(books: Iterable[Book]) -> list[tuple[str, int]]:
    """Компактне представлення для передачі в інші потоки/процеси."""
    return [(book.author, book.pages) for book in books]


def split_into_chunks(items: Sequence[T], parts: int) -> list[Sequence[T]]:
    size = max(1, math.ceil(len(items) / max(parts, 1)))
    return [items[start : start + size] for start in range(0, len(items), size)]


def stats_equal(
    first: dict[str, AuthorStats], second: dict[str, AuthorStats], tolerance: float = 1e-6
) -> bool:
    """Перевірка правильності: однакові ключі, цілі значення збігаються, float — з tolerance."""
    if first.keys() != second.keys():
        return False
    for key, left in first.items():
        right = second[key]
        if (left.books, left.total_pages, left.minimum, left.maximum) != (
            right.books,
            right.total_pages,
            right.minimum,
            right.maximum,
        ):
            return False
        if abs(left.average_pages - right.average_pages) > tolerance or abs(left.std - right.std) > tolerance:
            return False
    return True
