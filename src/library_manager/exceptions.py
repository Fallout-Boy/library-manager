"""Власні exceptions системи обліку книг."""


class LibraryError(Exception):
    """Базовий exception застосунку."""


class BookValidationError(LibraryError):
    """Дані книги некоректні."""


class DuplicateBookError(LibraryError):
    """Книга з таким ISBN уже є в каталозі."""
