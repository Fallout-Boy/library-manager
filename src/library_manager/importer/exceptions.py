"""Ієрархія exceptions модуля імпорту/експорту.

LibraryError (ЛР1)
└── ApplicationError
    ├── ConfigurationError
    └── DataError
        ├── DataImportError
        ├── RecordValidationError
        └── DataExportError
"""

from library_manager.exceptions import LibraryError


class ApplicationError(LibraryError):
    """Базовий exception застосунку імпорту/експорту."""


class ConfigurationError(ApplicationError):
    """Configuration відсутня або некоректна."""


class DataError(ApplicationError):
    """Базовий exception помилок даних."""


class DataImportError(DataError):
    """Вхідні дані неможливо прочитати."""


class RecordValidationError(DataError):
    """Окремий запис не пройшов validation."""

    def __init__(self, message: str, *, line_number: int | None = None,
                 field: str | None = None) -> None:
        super().__init__(message)
        self.line_number = line_number
        self.field = field


class DataExportError(DataError):
    """Результат неможливо записати."""
