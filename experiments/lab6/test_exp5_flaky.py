"""Експеримент 5. Flaky test і його детермінована версія."""

import random

from buggy import book_of_the_day

TITLES = ["Кобзар", "Лісова пісня"]


def test_book_of_the_day_flaky() -> None:
    assert book_of_the_day(TITLES) == "Кобзар"  # залежить від випадковості


def test_book_of_the_day_deterministic() -> None:
    first = book_of_the_day(TITLES, random.Random(42))
    second = book_of_the_day(TITLES, random.Random(42))
    assert first == second
    assert first in TITLES
