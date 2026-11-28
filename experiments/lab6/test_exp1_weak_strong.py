"""Експеримент 1. Weak vs strong tests."""

import pytest

from buggy import average_pages


def test_average_weak() -> None:
    average_pages([100, 300])  # код виконався, але результат не перевірено


def test_average_strong() -> None:
    assert average_pages([100, 300]) == pytest.approx(200)
