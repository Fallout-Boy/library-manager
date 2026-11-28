"""Генерація великого тестового CSV-файла каталогу книг.

Запуск: python -m book_catalog.streaming.generate_data 100000 [path]
"""

import csv
import random
import sys
from collections.abc import Iterator
from itertools import count, islice
from pathlib import Path

AUTHORS = (
    "Тарас Шевченко",
    "Леся Українка",
    "Іван Франко",
    "Михайло Коцюбинський",
    "Ліна Костенко",
    "Luciano Ramalho",
    "Eric Matthes",
    "Joshua Bloch",
    "Brett Slatkin",
    "Aditya Bhargava",
)
INVALID_SHARE = 0.01  # ~1 % некоректних записів


def isbn13(number: int) -> str:
    body = f"978{number:09d}"
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(body))
    return body + str((10 - total % 10) % 10)


def generate_rows(rng: random.Random) -> Iterator[list[str]]:
    """Нескінченний generator записів (itertools.count)."""
    for number in count(1):
        row = [
            isbn13(number),
            f"Книга {number}",
            rng.choice(AUTHORS),
            str(rng.randint(1900, 2026)),
            str(rng.randint(40, 1200)),
        ]
        if rng.random() < INVALID_SHARE:
            field = rng.randrange(5)
            row[field] = ["12345", "", "", "рік", "-5"][field]
        yield row


def generate_test_file(path: Path, records: int, seed: int = 2026) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["isbn", "title", "author", "year", "pages"])
        writer.writerows(islice(generate_rows(rng), records))  # обмеження islice


def main() -> None:
    records = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(f"data/generated/books_{records}.csv")
    generate_test_file(path, records)
    size_mb = path.stat().st_size / 1024 / 1024
    print(f"Створено {path}: {records:,} records, {size_mb:.1f} MB")


if __name__ == "__main__":
    main()
