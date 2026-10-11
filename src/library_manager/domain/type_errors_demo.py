"""Виправлена версія: type errors усунуто."""

from library_manager.domain.models import Author, Book
from library_manager.domain.repositories import InMemoryRepository

# Fix 1: значення відповідає анотації int
publication_year: int = 2020


# Fix 2: повертаємо int
def total_pages(books: list[Book]) -> int:
    return sum(book.pages for book in books)


# Fix 3: у repository книг додаються лише Book
repository = InMemoryRepository[Book]()

# Fix 4: авторів зберігаємо у звичайному dict, а не в repository з bound=HasId
authors: dict[str, Author] = {"franko": Author("Іван", "Франко")}
