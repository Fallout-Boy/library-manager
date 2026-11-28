"""Unit tests: validation рядків CSV, configuration, context managers (ЛР5)."""

import json
import logging
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from library_manager.domain.models import Book
from library_manager.importer import utils
from library_manager.importer.config import load_config
from library_manager.importer.exceptions import (
    ConfigurationError,
    DataExportError,
    RecordValidationError,
)
from library_manager.importer.exporters import JsonLinesExporter, get_exporter
from library_manager.importer.validators import parse_book

VALID_ROW = {"isbn": "9789660315105", "title": " Кобзар ", "author": "Тарас Шевченко",
             "year": "2019", "pages": "704"}


def test_parse_valid_row() -> None:
    book = parse_book(VALID_ROW, line_number=2, min_year=1800, max_year=2026)
    assert (book.title, book.year, book.pages) == ("Кобзар", 2019, 704)


@pytest.mark.parametrize(
    ("field", "value"),
    [("isbn", "12345"), ("title", ""), ("author", "  "), ("year", "1799"),
     ("year", "2027"), ("pages", "0"), ("pages", "багато")],
)
def test_malformed_record_reports_field(field: str, value: str) -> None:
    row = VALID_ROW | {field: value}
    with pytest.raises(RecordValidationError) as exc_info:
        parse_book(row, line_number=7, min_year=1800, max_year=2026)
    assert exc_info.value.field == field
    assert exc_info.value.line_number == 7


def test_year_error_keeps_original_cause() -> None:
    with pytest.raises(RecordValidationError) as exc_info:
        parse_book(VALID_ROW | {"year": "wrong"}, line_number=2, min_year=1800, max_year=2026)
    assert isinstance(exc_info.value.__cause__, ValueError)


def write_config(directory: Path, *, min_year: int = 1800, max_year: int = 2026,
                 output: str = "out/books.json") -> Path:
    (directory / "books.csv").write_text("isbn,title,author,year,pages\n", encoding="utf-8")
    path = directory / "config.yaml"
    path.write_text(
        "input:\n  path: books.csv\n"
        f"output:\n  path: {output}\n"
        f"processing:\n  min_year: {min_year}\n  max_year: {max_year}\n  skip_invalid: true\n"
        "logging:\n  level: info\n  path: logs/app.log\n",
        encoding="utf-8",
    )
    return path


def test_load_config_with_relative_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)  # відносні шляхи config рахуються від поточного каталогу
    config = load_config(write_config(tmp_path, min_year=1900, max_year=2000))

    assert (config.processing.min_year, config.processing.max_year) == (1900, 2000)
    assert config.logging.level == "INFO"
    assert config.output_path == Path("out/books.json")


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [({"min_year": 2000, "max_year": 1900}, "Year range"),
     ({"max_year": 3000}, "Year range"),
     ({"output": "out/books.xml"}, ".json or .jsonl")],
)
def test_invalid_config_fails_fast(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                   kwargs: dict[str, object], message: str) -> None:
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ConfigurationError, match=message):
        load_config(write_config(tmp_path, **kwargs))  # type: ignore[arg-type]


def test_missing_config_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="not found") as exc_info:
        load_config(tmp_path / "absent.yaml")
    assert isinstance(exc_info.value.__cause__, FileNotFoundError)


def test_atomic_write_keeps_old_file_on_error(tmp_path: Path) -> None:
    target = tmp_path / "books.json"
    target.write_text("old", encoding="utf-8")

    with pytest.raises(RuntimeError):
        with utils.atomic_write(target) as file:
            file.write("half-written")
            raise RuntimeError("crash")

    assert target.read_text(encoding="utf-8") == "old"
    assert not (tmp_path / "books.json.tmp").exists()  # cleanup context manager


def test_logged_operation_with_deterministic_time(monkeypatch: pytest.MonkeyPatch,
                                                  caplog: pytest.LogCaptureFixture) -> None:
    ticks: Iterator[float] = iter([10.0, 12.5])
    monkeypatch.setattr(utils, "perf_counter", lambda: next(ticks))

    with caplog.at_level(logging.INFO, logger=utils.__name__):
        with utils.logged_operation("Import"):
            pass

    assert "Import finished in 2.500000 s" in caplog.text


def test_json_lines_export(tmp_path: Path, make_domain_book: Callable[..., Book]) -> None:
    path = tmp_path / "books.jsonl"
    count = JsonLinesExporter().export([make_domain_book()], path)

    lines = path.read_text(encoding="utf-8").splitlines()
    assert count == 1
    assert json.loads(lines[0])["title"] == "Кобзар"


def test_unsupported_export_format(tmp_path: Path) -> None:
    with pytest.raises(DataExportError, match="Unsupported"):
        get_exporter(tmp_path / "books.xml")
