"""Domain entities: Author, Book, EBook, BookCatalog, LibraryRegistry."""

from collections.abc import Iterator
from dataclasses import dataclass, field

from library_manager.domain.value_objects import ISBN, PublicationInfo


@dataclass(frozen=True, slots=True)
class Author:
    first_name: str
    last_name: str

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    def __str__(self) -> str:
        return self.full_name


@dataclass(eq=False)
class Book:
    """Entity: ідентичність книги визначається ISBN."""

    isbn: ISBN
    title: str
    author: Author
    publication: PublicationInfo
    _pages: int  # encapsulation: змінюється лише через property pages

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("Book title cannot be empty")
        self.pages = self._pages  # перевірка через setter

    @property
    def id(self) -> str:
        return self.isbn.value

    @property
    def pages(self) -> int:
        return self._pages

    @pages.setter
    def pages(self, value: int) -> None:
        if value <= 0:
            raise ValueError("Number of pages must be positive")
        self._pages = value

    @property
    def year(self) -> int:
        return self.publication.year

    def describe(self) -> str:
        return f"«{self.title}» — {self.author}, {self.publication}, {self.pages} с."

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Book):
            return NotImplemented
        return self.isbn == other.isbn

    def __hash__(self) -> int:
        return hash(self.isbn)

    def __lt__(self, other: "Book") -> bool:
        return self.pages < other.pages

    def __str__(self) -> str:
        return f"{self.title} ({self.author})"


@dataclass(eq=False)
class EBook(Book):
    """Inheritance: електронна книга є книгою (is-a) з додатковими даними."""

    file_format: str = "PDF"
    size_mb: float = 1.0

    def describe(self) -> str:
        return f"{super().describe()} [e-book {self.file_format}, {self.size_mb} MB]"


@dataclass
class BookCatalog:
    """Custom collection class. Composition: каталог має (has-a) книги."""

    name: str
    _books: dict[str, Book] = field(default_factory=dict)

    def add(self, book: Book) -> None:
        if book.id in self._books:
            raise ValueError(f"Book {book.isbn} already in catalog {self.name!r}")
        self._books[book.id] = book

    def __len__(self) -> int:
        return len(self._books)

    def __iter__(self) -> Iterator[Book]:
        return iter(self._books.values())

    def __contains__(self, item: object) -> bool:
        if isinstance(item, Book):
            return item.id in self._books
        if isinstance(item, ISBN):
            return item.value in self._books
        return False

    def __getitem__(self, isbn: str) -> Book:
        return self._books[ISBN(isbn).value]

    @property
    def total_pages(self) -> int:
        return sum(book.pages for book in self)


@dataclass
class LibraryRegistry:
    """Реєстр бібліотеки: складається з декількох каталогів (composition)."""

    name: str
    catalogs: dict[str, BookCatalog] = field(default_factory=dict)

    def catalog(self, name: str) -> BookCatalog:
        if name not in self.catalogs:
            self.catalogs[name] = BookCatalog(name)
        return self.catalogs[name]

    def all_books(self) -> Iterator[Book]:
        for catalog in self.catalogs.values():
            yield from catalog

    def __len__(self) -> int:
        return sum(len(catalog) for catalog in self.catalogs.values())
