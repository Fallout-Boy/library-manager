"""Джерело даних: streaming читання файлів."""

from collections.abc import Iterator
from itertools import chain, islice
from pathlib import Path


def read_lines(path: Path) -> Iterator[str]:
    """Генератор читає файл построково, не завантажуючи його в пам'ять."""
    with path.open("r", encoding="utf-8", newline="") as file:
        yield from file


def read_many(*paths: Path) -> Iterator[str]:
    """Об'єднує декілька файлів в один потік (itertools.chain).

    Заголовок CSV залишається лише з першого файла (islice пропускає
    перший рядок наступних файлів). Файли відкриваються лише тоді,
    коли до них доходить черга.
    """
    return chain.from_iterable(
        islice(read_lines(path), 1 if number else 0, None)
        for number, path in enumerate(paths)
    )
