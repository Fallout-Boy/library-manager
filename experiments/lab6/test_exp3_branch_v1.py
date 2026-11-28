"""Експеримент 3, крок 1: лише 700 і 300 сторінок."""

import pytest

from buggy import classify_book_size


@pytest.mark.parametrize(("pages", "size"), [(700, "long"), (300, "medium")])
def test_classify(pages: int, size: str) -> None:
    assert classify_book_size(pages) == size
