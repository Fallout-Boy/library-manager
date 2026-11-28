"""Unit tests: LibraryService і ReportService з test doubles (Mock, fake)."""

from collections.abc import Callable
from unittest.mock import Mock, create_autospec

import pytest

from library_manager.domain.models import Book
from library_manager.domain.repositories import InMemoryRepository, Repository
from library_manager.domain.services import BookExporter, LibraryService, ReportService
from library_manager.exceptions import DuplicateBookError


def test_add_book_notifies_once(library: LibraryService, notifier: Mock,
                                make_domain_book: Callable[..., Book]) -> None:
    library.add_book(make_domain_book())

    # interaction assertion: перевіряємо, ЯК сервіс використав залежність
    notifier.notify.assert_called_once_with("Додано книгу Кобзар (Тарас Шевченко)")


def test_duplicate_book_is_not_notified(library: LibraryService, notifier: Mock,
                                        make_domain_book: Callable[..., Book]) -> None:
    library.add_book(make_domain_book())
    notifier.reset_mock()

    with pytest.raises(DuplicateBookError):
        library.add_book(make_domain_book())

    notifier.notify.assert_not_called()


def test_search_by_author_uses_repository_return_value(make_domain_book: Callable[..., Book]) -> None:
    # autospec: Mock має лише методи справжнього Repository
    repository = create_autospec(Repository, instance=True)
    repository.all.return_value = [
        make_domain_book(),
        make_domain_book(isbn="9786175850237", title="Захар Беркут", author="Іван Франко"),
    ]
    service = LibraryService(repository, Mock())

    result = service.search_by_author("франко")

    assert [book.title for book in result] == ["Захар Беркут"]
    repository.all.assert_called_once_with()


def test_repository_failure_stops_notification(make_domain_book: Callable[..., Book]) -> None:
    repository = create_autospec(Repository, instance=True)
    repository.get.return_value = None
    repository.add.side_effect = OSError("disk is full")
    notifier = Mock()
    service = LibraryService(repository, notifier)

    with pytest.raises(OSError, match="disk is full"):
        service.add_book(make_domain_book())

    notifier.notify.assert_not_called()  # небажаної взаємодії не відбулося


def test_filter_by_year_and_largest_with_fake(fake_repository: InMemoryRepository[Book],
                                              make_domain_book: Callable[..., Book]) -> None:
    service = LibraryService(fake_repository, Mock())
    service.add_book(make_domain_book(isbn="9789660145726", title="Лісова пісня",
                                      author="Леся Українка", year=2021, pages=192))
    service.add_book(make_domain_book())  # 2019, 704 с.

    assert [b.year for b in service.filter_by_year(2018, 2022)] == [2019, 2021]
    largest = service.largest_book()
    assert largest is not None and largest.pages == 704
    assert fake_repository.add_calls == 2  # type: ignore[attr-defined]


def test_largest_book_in_empty_catalog(library: LibraryService) -> None:
    assert library.largest_book() is None


def test_report_export_delegates_to_exporter(repository: InMemoryRepository[Book],
                                             make_domain_book: Callable[..., Book]) -> None:
    repository.add(make_domain_book())
    exporter = create_autospec(BookExporter, instance=True)
    exporter.export.return_value = "isbn,title\n9789660315105,Кобзар"
    report = ReportService(repository, exporter)

    assert report.export() == "isbn,title\n9789660315105,Кобзар"
    exporter.export.assert_called_once_with(repository.all())


def test_report_summary_average_pages(repository: InMemoryRepository[Book],
                                      make_domain_book: Callable[..., Book]) -> None:
    repository.add(make_domain_book(pages=100))
    repository.add(make_domain_book(isbn="9781492056355", pages=201))
    summary = ReportService(repository, Mock()).summary()

    assert summary["books"] == 2
    assert summary["average_pages"] == pytest.approx(150.5)


def test_report_summary_empty(repository: InMemoryRepository[Book]) -> None:
    assert ReportService(repository, Mock()).summary()["average_pages"] == 0.0


@pytest.mark.parametrize("query", ["франко", "  Франко  ", "ІВАН франко"])
def test_search_by_author_ignores_case_and_spaces(library: LibraryService, query: str,
                                                  make_domain_book: Callable[..., Book]) -> None:
    library.add_book(make_domain_book(isbn="9786175850237", title="Захар Беркут", author="Іван Франко"))
    assert [book.title for book in library.search_by_author(query)] == ["Захар Беркут"]


def test_search_by_title_ignores_surrounding_spaces(library: LibraryService,
                                                    make_domain_book: Callable[..., Book]) -> None:
    library.add_book(make_domain_book())
    assert len(library.search_by_title("  кобзар ")) == 1
