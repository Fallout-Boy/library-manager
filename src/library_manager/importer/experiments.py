"""Експерименти ЛР5.

python -m library_manager.importer.experiments prepare    # дані для strict/tolerant
python -m library_manager.importer.experiments memory     # streaming vs eager
python -m library_manager.importer.experiments chaining   # exception chaining
python -m library_manager.importer.experiments atomic     # atomic output
"""

import csv
import hashlib
import logging
import sys
import traceback
import tracemalloc
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from time import perf_counter

from library_manager.domain.models import Book
from library_manager.importer.config import configure_default_logging
from library_manager.importer.exceptions import DataExportError, RecordValidationError
from library_manager.importer.exporters import JsonExporter
from library_manager.importer.services import ImportStatistics, import_books
from library_manager.importer.validators import parse_book
from library_manager.streaming.generate_data import generate_test_file, isbn13

GENERATED = Path("data/generated")
# позиція запису → (isbn або None = коректний ISBN, title, author, year, pages)
INVALID_ROWS: dict[int, tuple[str | None, str, str, str, str]] = {
    137: ("9789660000019", "Зламаний ISBN", "Автор", "2020", "100"),
    250: (None, "", "Автор", "2020", "100"),
    333: (None, "Без автора", "", "2020", "100"),
    420: (None, "Рік-текст", "Автор", "рік", "100"),
    512: (None, "Майбутнє", "Автор", "2099", "100"),
    600: (None, "Дуже стара", "Автор", "1700", "100"),
    701: (None, "Нуль сторінок", "Автор", "2020", "0"),
    808: (None, "Від'ємні", "Автор", "2020", "-12"),
    905: ("12345", "Короткий ISBN", "Автор", "2020", "100"),
    999: (None, "Сторінки-текст", "Автор", "2020", "багато"),
}


def prepare() -> None:
    """1000 valid + 10 invalid records."""
    path = GENERATED / "strict_tolerant.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["isbn", "title", "author", "year", "pages"])
        valid = 0
        for position in range(1, 1011):
            if position in INVALID_ROWS:
                isbn, *fields = INVALID_ROWS[position]
                writer.writerow([isbn or isbn13(900_000 + position), *fields])
            else:
                valid += 1
                writer.writerow([isbn13(valid), f"Книга {valid}", "Іван Франко",
                                 "2001", str(100 + valid)])
    print(f"Створено {path}: {valid} valid + {len(INVALID_ROWS)} invalid records")


# ---------- Експеримент 2: streaming vs eager ----------
def eager_import(path: Path) -> list[Book]:
    with path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))  # увесь файл у пам'яті
    books: list[Book] = []
    for line_number, row in enumerate(rows, start=2):
        try:
            books.append(parse_book(row, line_number=line_number, min_year=1800, max_year=2026))
        except RecordValidationError:
            pass
    return books


def streaming_import(path: Path) -> Iterator[Book]:
    return import_books(path, min_year=1800, max_year=2026, skip_invalid=True,
                        statistics=ImportStatistics())


def consume(function: Callable[[Path], Iterable[Book]], path: Path) -> int:
    count = 0
    for _ in function(path):
        count += 1
    return count


def measure(function: Callable[[Path], Iterable[Book]], path: Path) -> tuple[float, float, int]:
    start = perf_counter()
    count = consume(function, path)
    elapsed = perf_counter() - start
    tracemalloc.start()
    consume(function, path)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return elapsed, peak / 1024 / 1024, count


def memory() -> None:
    logging.disable(logging.WARNING)  # не друкувати warning для кожного invalid record
    print(f"{'Records':>8} | {'Eager time':>10} | {'Streaming time':>14} | "
          f"{'Eager peak RAM':>14} | {'Streaming peak RAM':>18} | {'valid':>7}")
    print("-" * 88)
    for size in (10_000, 100_000, 500_000):
        path = GENERATED / f"books_{size}.csv"
        if not path.exists():
            generate_test_file(path, size)
        e_time, e_peak, e_count = measure(eager_import, path)
        s_time, s_peak, s_count = measure(streaming_import, path)
        assert e_count == s_count
        print(f"{size:>8,} | {e_time:>8.3f} s | {s_time:>12.3f} s | "
              f"{e_peak:>11.1f} MB | {s_peak:>15.3f} MB | {s_count:>7,}")


# ---------- Експеримент 3: exception chaining ----------
def chaining() -> None:
    row = {"isbn": "9789660315105", "title": "Кобзар", "author": "Тарас Шевченко",
           "year": "wrong", "pages": "704"}
    try:
        parse_book(row, line_number=2, min_year=1800, max_year=2026)
    except RecordValidationError as error:
        traceback.print_exception(error, file=sys.stdout)
        print("\nerror.__cause__ =", repr(error.__cause__))
        print("error.field =", error.field, "| error.line_number =", error.line_number)


# ---------- Експеримент 4: atomic output ----------
def failing_books(books: list[Book], fail_after: int) -> Iterator[Book]:
    for number, book in enumerate(books, start=1):
        if number > fail_after:
            raise OSError("No space left on device (simulated)")
        yield book


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def atomic() -> None:
    output = Path("output/atomic_demo.json")
    books = list(streaming_import(Path("data/books.csv")))
    exporter = JsonExporter()
    exported = exporter.export(books, output)
    before = digest(output)
    print(f"1) Успішний export: {exported} records, sha256={before}")

    try:
        exporter.export(failing_books(books, fail_after=3), output)
    except DataExportError as error:
        print(f"2) Export з помилкою: {type(error).__name__}: {error}")
        print(f"   cause: {type(error.__cause__).__name__}: {error.__cause__}")

    after = digest(output)
    tmp = output.with_name(output.name + ".tmp")
    print(f"3) Попередній output не пошкоджено: sha256={after}, однаковий = {before == after}")
    print(f"4) Temporary file {tmp.name} існує: {tmp.exists()}")


def main() -> None:
    configure_default_logging()
    commands = {"prepare": prepare, "memory": memory, "chaining": chaining, "atomic": atomic}
    commands[sys.argv[1] if len(sys.argv) > 1 else "prepare"]()


if __name__ == "__main__":
    main()
