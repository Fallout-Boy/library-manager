"""Експеримент 2. Високий coverage без assertions."""

from buggy import average_pages, classify_book_size


def test_touch_everything() -> None:
    average_pages([])
    average_pages([100, 300])
    classify_book_size(700)
    classify_book_size(300)
    classify_book_size(100)
