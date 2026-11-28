"""Експеримент 6. Ізоляція файлової системи через tmp_path."""

import json
from pathlib import Path

from library_manager.domain.dto import book_from_payload
from library_manager.importer.exporters import JsonExporter

PAYLOAD = {"isbn": "9789660315105", "title": "Кобзар", "author": "Тарас Шевченко",
           "year": 2019, "pages": 704}


def test_export_writes_only_to_tmp_path(tmp_path: Path) -> None:
    output = tmp_path / "books.json"
    JsonExporter().export([book_from_payload(PAYLOAD)], output)

    print(f"\ntmp_path = {tmp_path}")
    assert json.loads(output.read_text(encoding="utf-8"))[0]["title"] == "Кобзар"
    assert list(tmp_path.iterdir()) == [output]
