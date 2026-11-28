"""Integration tests: CSV import → validation → search → JSON export."""

import json
from collections.abc import Callable
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import pytest

from library_manager.domain.catalog_sync import CatalogSyncService
from library_manager.domain.dto import BookPayload
from library_manager.domain.repositories import InMemoryRepository
from library_manager.domain.services import JsonBookExporter, LibraryService, ReportService
from library_manager.importer.exceptions import RecordValidationError
from library_manager.importer.exporters import JsonExporter
from library_manager.importer.main import run
from library_manager.importer.services import ImportStatistics, import_books

pytestmark = pytest.mark.integration

ROWS = (
    "9789660315105,Кобзар,Тарас Шевченко,2019,704\n"
    "9789660145726,Лісова пісня,Леся Українка,2021,192\n"
    "978149205,Broken ISBN,Unknown,2020,100\n"
    "9781492056355,Fluent Python,Luciano Ramalho,2022,1012\n"
)


def test_tolerant_import_then_json_export(write_csv: Callable[..., Path], tmp_path: Path) -> None:
    stats = ImportStatistics()
    books = import_books(write_csv(ROWS), min_year=1800, max_year=2026,
                         skip_invalid=True, statistics=stats)
    output = tmp_path / "out" / "books.json"

    exported = JsonExporter().export(books, output)

    data = json.loads(output.read_text(encoding="utf-8"))
    assert exported == 3
    assert (stats.total, stats.valid, stats.invalid) == (4, 3, 1)
    assert [item["title"] for item in data] == ["Кобзар", "Лісова пісня", "Fluent Python"]


def test_strict_import_stops_without_output(write_csv: Callable[..., Path], tmp_path: Path) -> None:
    output = tmp_path / "books.json"
    books = import_books(write_csv(ROWS), min_year=1800, max_year=2026,
                         skip_invalid=False, statistics=ImportStatistics())

    with pytest.raises(RecordValidationError) as exc_info:
        JsonExporter().export(books, output)

    assert exc_info.value.line_number == 4
    assert not output.exists()  # atomic output: часткового файла немає


def test_full_application_run_with_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                          write_csv: Callable[..., Path],
                                          isolated_logging: None) -> None:
    monkeypatch.chdir(tmp_path)
    write_csv(ROWS)
    config = tmp_path / "config.yaml"
    config.write_text(
        "input:\n  path: books.csv\noutput:\n  path: result/books.jsonl\n"
        "processing:\n  min_year: 2020\n  max_year: 2026\n  skip_invalid: true\n"
        "logging:\n  level: INFO\n  path: logs/importer.log\n",
        encoding="utf-8",
    )

    assert run(config) == 0

    lines = (tmp_path / "result" / "books.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["year"] for line in lines] == [2021, 2022]  # рік з config
    assert "invalid=2" in (tmp_path / "logs" / "importer.log").read_text(encoding="utf-8")


async def test_async_catalog_import_search_export(make_payload: Callable[..., BookPayload]) -> None:
    repository = InMemoryRepository()
    library = LibraryService(repository, Mock())
    catalog = AsyncMock()
    catalog.fetch_books.return_value = [
        make_payload(),
        make_payload(isbn="9789660394322", title="Тіні забутих предків",
                     author="Михайло Коцюбинський", year=2020, pages=160),
    ]

    await CatalogSyncService(catalog, library).sync_author("будь-який")
    found = library.search_by_author("коцюбинський")
    exported = json.loads(ReportService(repository, JsonBookExporter()).export())

    assert [book.title for book in found] == ["Тіні забутих предків"]
    assert {item["isbn"] for item in exported} == {"9789660315105", "9789660394322"}
