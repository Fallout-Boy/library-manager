"""Immutable value objects."""

from dataclasses import dataclass

MIN_YEAR = 1450
MAX_YEAR = 2026


@dataclass(frozen=True, slots=True)
class ISBN:
    """ISBN-13 з перевіркою контрольної цифри."""

    value: str

    def __post_init__(self) -> None:
        digits = self.value.replace("-", "").replace(" ", "")
        if len(digits) != 13 or not digits.isdigit():
            raise ValueError(f"ISBN must contain 13 digits: {self.value!r}")
        total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(digits[:12]))
        if (10 - total % 10) % 10 != int(digits[12]):
            raise ValueError(f"Invalid ISBN check digit: {self.value!r}")
        # frozen dataclass: зберігаємо нормалізоване значення через object.__setattr__
        object.__setattr__(self, "value", digits)

    def __str__(self) -> str:
        v = self.value
        return f"{v[:3]}-{v[3:4]}-{v[4:8]}-{v[8:12]}-{v[12]}"


@dataclass(frozen=True, slots=True, order=True)
class PublicationInfo:
    """Відомості про видання. order=True дає <, <= ... за (year, publisher)."""

    year: int
    publisher: str = "—"

    def __post_init__(self) -> None:
        if not MIN_YEAR <= self.year <= MAX_YEAR:
            raise ValueError(f"Publication year must be in {MIN_YEAR}..{MAX_YEAR}")

    def __str__(self) -> str:
        return f"{self.publisher}, {self.year}"
