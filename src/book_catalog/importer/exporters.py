"""Streaming JSON / JSON Lines export з atomic output."""

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Protocol

from book_catalog.domain.dto import book_to_payload
from book_catalog.domain.models import Book
from book_catalog.importer.exceptions import DataExportError
from book_catalog.importer.utils import atomic_write


class Exporter(Protocol):
    def export(self, books: Iterable[Book], path: Path) -> int: ...


class JsonExporter:
    """JSON array, що записується потоково (записи не накопичуються у list)."""

    def export(self, books: Iterable[Book], path: Path) -> int:
        count = 0
        try:
            with atomic_write(path) as file:
                file.write("[")
                for book in books:
                    file.write(",\n  " if count else "\n  ")
                    json.dump(book_to_payload(book), file, ensure_ascii=False)
                    count += 1
                file.write("\n]\n" if count else "]\n")
        except (OSError, TypeError) as error:
            raise DataExportError(f"Cannot export data to {path}") from error
        return count


class JsonLinesExporter:
    """JSON Lines: один JSON object на рядок."""

    def export(self, books: Iterable[Book], path: Path) -> int:
        count = 0
        try:
            with atomic_write(path) as file:
                for book in books:
                    file.write(json.dumps(book_to_payload(book), ensure_ascii=False) + "\n")
                    count += 1
        except (OSError, TypeError) as error:
            raise DataExportError(f"Cannot export data to {path}") from error
        return count


def get_exporter(path: Path) -> Exporter:
    """Автоматичний вибір формату за розширенням output file."""
    exporters: dict[str, Exporter] = {".json": JsonExporter(), ".jsonl": JsonLinesExporter()}
    try:
        return exporters[path.suffix]
    except KeyError as error:
        raise DataExportError(f"Unsupported output format: {path.suffix!r}") from error
