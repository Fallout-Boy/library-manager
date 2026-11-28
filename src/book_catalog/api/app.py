"""FastAPI application: REST API каталогу книг.

Запуск: book-catalog  (або uvicorn book_catalog.api.app:create_app --factory --reload)
Документація: http://127.0.0.1:8000/docs
Конфігурація: environment variables DATABASE_URL, APP_ENV, LOG_LEVEL (див. book_catalog.config)
"""

import asyncio
import logging
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from book_catalog.api.schemas import (
    AuthorCreate,
    AuthorRead,
    AuthorSummary,
    BookCreate,
    BookRead,
    BookStatistics,
    BookUpdate,
    ErrorResponse,
    HealthStatus,
)
from book_catalog.config import configure_logging, get_settings
from book_catalog.persistence.database import init_db, make_engine, make_session_factory
from book_catalog.persistence.models import BookModel
from book_catalog.persistence.repositories import AuthorRepository, BookRepository
from book_catalog.persistence.services import CatalogService, NewBook, PersistenceError

SUMMARY_CONCURRENCY = 3  # скільки авторів обробляється одночасно (Semaphore)
SUMMARY_TIMEOUT = 2.0  # секунд на одного автора
logger = logging.getLogger(__name__)


def to_book_read(book: BookModel) -> BookRead:
    return BookRead(
        id=book.id,
        title=book.title,
        author_id=book.author_id,
        author=book.author.name,
        year=book.year,
        pages=book.pages,
        isbn=book.isbn,
    )


def get_sessions(request: Request) -> sessionmaker[Session]:
    sessions: sessionmaker[Session] = request.app.state.sessions
    return sessions


def get_session(sessions: Annotated[sessionmaker[Session], Depends(get_sessions)]) -> Iterator[Session]:
    """Dependency injection: окрема сесія БД на кожен запит."""
    with sessions() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
SessionsDep = Annotated[sessionmaker[Session], Depends(get_sessions)]
NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"model": ErrorResponse}}


def create_app(database_url: str | None = None) -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    engine = make_engine(database_url or settings.database_url)
    init_db(engine)  # таблиці створюються, якщо їх ще немає (основний шлях — alembic)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "%s %s started (environment=%s)", settings.app_name, settings.version, settings.environment
        )
        yield
        engine.dispose()

    app = FastAPI(
        title=f"{settings.app_name} API",
        version=settings.version,
        description="REST API системи обліку книг (варіант 2): книги, автори, статистика.",
        lifespan=lifespan,
    )
    app.state.engine = engine
    app.state.sessions = make_session_factory(engine)

    @app.exception_handler(PersistenceError)
    async def persistence_error_handler(_: Request, error: PersistenceError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(error)})

    @app.get("/health", response_model=HealthStatus, tags=["service"])
    def health(session: SessionDep) -> HealthStatus:
        """Перевірка для Docker/оркестратора: застосунок працює і БД відповідає."""
        session.execute(text("SELECT 1"))
        return HealthStatus(
            status="ok", environment=settings.environment, version=settings.version, database="ok"
        )

    # ---------------- books ----------------
    @app.get("/books", response_model=list[BookRead], tags=["books"])
    def list_books(
        session: SessionDep,
        author: Annotated[str | None, Query(description="Частина імені автора")] = None,
        year_from: Annotated[int | None, Query(ge=1450, le=2026)] = None,
        year_to: Annotated[int | None, Query(ge=1450, le=2026)] = None,
        sort: Literal["id", "year", "pages", "title"] = "id",
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> list[BookRead]:
        repository = BookRepository(session)
        books = repository.search_by_author(author) if author else repository.list_all()
        if year_from is not None:
            books = [b for b in books if b.year >= year_from]
        if year_to is not None:
            books = [b for b in books if b.year <= year_to]
        books.sort(key=lambda b: getattr(b, sort))
        return [to_book_read(b) for b in books[offset : offset + limit]]

    @app.get("/books/statistics", response_model=BookStatistics, tags=["books"])
    def book_statistics(session: SessionDep) -> BookStatistics:
        repository = BookRepository(session)
        largest = repository.largest_book()
        return BookStatistics(
            books=repository.count(),
            average_pages=round(repository.average_pages(), 2),
            largest_book=to_book_read(largest) if largest else None,
        )

    @app.get("/books/{book_id}", response_model=BookRead, responses=NOT_FOUND, tags=["books"])
    def get_book(book_id: int, session: SessionDep) -> BookRead:
        book = BookRepository(session).get(book_id)
        if book is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Book {book_id} not found")
        return to_book_read(book)

    @app.post(
        "/books",
        response_model=BookRead,
        status_code=status.HTTP_201_CREATED,
        responses={409: {"model": ErrorResponse}},
        tags=["books"],
    )
    def create_book(payload: BookCreate, sessions: SessionsDep, session: SessionDep) -> BookRead:
        created = CatalogService(sessions).add_book(
            payload.author, NewBook(payload.title, payload.year, payload.pages, payload.isbn)
        )
        book = BookRepository(session).get(created.id)
        assert book is not None
        return to_book_read(book)

    @app.patch("/books/{book_id}", response_model=BookRead, responses=NOT_FOUND, tags=["books"])
    def update_book(book_id: int, payload: BookUpdate, session: SessionDep) -> BookRead:
        repository = BookRepository(session)
        book = repository.update(book_id, **payload.model_dump(exclude_unset=True))
        if book is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Book {book_id} not found")
        session.commit()
        return to_book_read(book)

    @app.delete(
        "/books/{book_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND, tags=["books"]
    )
    def delete_book(book_id: int, session: SessionDep) -> Response:
        if not BookRepository(session).delete(book_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Book {book_id} not found")
        session.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    # ---------------- authors ----------------
    @app.get("/authors", response_model=list[AuthorRead], tags=["authors"])
    def list_authors(session: SessionDep) -> list[AuthorRead]:
        return [AuthorRead.model_validate(a) for a in AuthorRepository(session).list_all()]

    @app.post(
        "/authors",
        response_model=AuthorRead,
        status_code=status.HTTP_201_CREATED,
        responses={409: {"model": ErrorResponse}},
        tags=["authors"],
    )
    def create_author(payload: AuthorCreate, session: SessionDep) -> AuthorRead:
        repository = AuthorRepository(session)
        if repository.get_by_name(payload.name) is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, f"Author {payload.name!r} already exists")
        author = repository.add(payload.name)
        session.commit()
        return AuthorRead.model_validate(author)

    @app.get("/authors/summary", response_model=list[AuthorSummary], tags=["authors"])
    async def authors_summary(
        sessions: SessionsDep,
        ids: Annotated[list[int], Query(min_length=1, max_length=50)],
    ) -> list[AuthorSummary]:
        """Паралельно збирає статистику кількох авторів (Task + gather + Semaphore + timeout)."""
        semaphore = asyncio.Semaphore(SUMMARY_CONCURRENCY)

        async def one(author_id: int) -> AuthorSummary | None:
            async with semaphore:  # не більше SUMMARY_CONCURRENCY запитів до БД одночасно
                async with asyncio.timeout(SUMMARY_TIMEOUT):
                    return await asyncio.to_thread(_author_summary, sessions, author_id)

        tasks = [asyncio.create_task(one(author_id)) for author_id in ids]
        results = await asyncio.gather(*tasks)
        return [summary for summary in results if summary is not None]

    @app.get(
        "/authors/{author_id}/books", response_model=list[BookRead], responses=NOT_FOUND, tags=["authors"]
    )
    def author_books(author_id: int, session: SessionDep) -> list[BookRead]:
        author = AuthorRepository(session).get(author_id)
        if author is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Author {author_id} not found")
        return [to_book_read(b) for b in author.books]

    return app


def _author_summary(sessions: sessionmaker[Session], author_id: int) -> AuthorSummary | None:
    with sessions() as session:
        author = AuthorRepository(session).get(author_id)
        if author is None:
            return None
        pages = [book.pages for book in author.books]
        return AuthorSummary(
            author=AuthorRead.model_validate(author),
            books=len(pages),
            total_pages=sum(pages),
            average_pages=round(sum(pages) / len(pages), 2) if pages else 0.0,
        )
