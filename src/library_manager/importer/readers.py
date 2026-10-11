"""Streaming читання CSV."""

import csv
from collections.abc import Iterator
from pathlib import Path

from library_manager.importer.exceptions import DataImportError

REQUIRED_COLUMNS = frozenset({"isbn", "title", "author", "year", "pages"})


def read_csv_rows(path: Path) -> Iterator[tuple[int, dict[str, str]]]:
    """Повертає (номер рядка у файлі, row) по одному запису."""
    try:
        with path.open("r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            missing = REQUIRED_COLUMNS - set(reader.fieldnames or ())
            if missing:
                raise DataImportError(
                    f"Missing CSV columns in {path}: {', '.join(sorted(missing))}"
                )
            for row in reader:
                yield reader.line_num, row
    except OSError as error:
        raise DataImportError(f"Cannot read input file: {path}") from error
    except (csv.Error, UnicodeDecodeError) as error:
        raise DataImportError(f"Malformed CSV file: {path}") from error
