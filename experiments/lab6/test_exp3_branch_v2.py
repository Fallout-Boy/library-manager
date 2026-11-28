"""Експеримент 3, крок 2: додано 100 сторінок (гілка "short")."""

import pytest

from buggy import classify_book_size


@pytest.mark.parametrize(("pages", "size"), [(700, "long"), (300, "medium"), (100, "short")])
def test_classify(pages: int, size: str) -> None:
    assert classify_book_size(pages) == size
