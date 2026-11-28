"""Код для експериментів ЛР6 (не частина пакета)."""

import random
from collections.abc import Sequence


def average_pages(pages: Sequence[int]) -> float:
    """Навмисна помилка: ділення на len + 1 замість len."""
    if not pages:
        return 0.0
    return sum(pages) / (len(pages) + 1)


def classify_book_size(pages: int) -> str:
    if pages >= 500:
        return "long"
    if pages >= 150:
        return "medium"
    return "short"


def book_of_the_day(titles: Sequence[str], rng: random.Random | None = None) -> str:
    """Випадкова рекомендація; rng можна передати для детермінованих tests."""
    return (rng or random).choice(list(titles))
