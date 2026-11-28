"""Асинхронний HTTP-клієнт Book Catalog API (httpx.AsyncClient).

Демонстрація (сервер має бути запущений):
    python -m library_manager.api.client http://127.0.0.1:8000 1 2 3 4
"""

import asyncio
import logging
import sys
import time
from collections.abc import Sequence
from typing import Any

import httpx

from library_manager.domain.dto import BookPayload

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = httpx.Timeout(5.0, connect=2.0)
RETRY_STATUSES = frozenset({502, 503, 504})


class ApiUnavailableError(Exception):
    """Сервіс не відповів навіть після всіх повторних спроб."""


async def get_json_with_retry(
    client: httpx.AsyncClient,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    retries: int = 3,
    backoff: float = 0.2,
) -> Any:
    """GET з retry та exponential backoff: 0.2 с, 0.4 с, 0.8 с ..."""
    for attempt in range(1, retries + 1):
        try:
            response = await client.get(url, params=params)
            if response.status_code not in RETRY_STATUSES:
                response.raise_for_status()
                return response.json()
            logger.warning("GET %s -> %s (attempt %s/%s)", url, response.status_code, attempt, retries)
        except (httpx.TimeoutException, httpx.TransportError) as error:
            logger.warning("GET %s failed: %r (attempt %s/%s)", url, error, attempt, retries)
            if attempt == retries:
                raise ApiUnavailableError(f"{url} is unavailable") from error
        if attempt < retries:
            await asyncio.sleep(backoff * 2 ** (attempt - 1))
    raise ApiUnavailableError(f"{url} returned server errors {retries} times")


async def fetch_author_books(
    client: httpx.AsyncClient, author_id: int, semaphore: asyncio.Semaphore
) -> tuple[int, list[dict[str, Any]]]:
    async with semaphore:  # обмеження кількості одночасних HTTP-запитів
        books = await get_json_with_retry(client, f"/authors/{author_id}/books")
        return author_id, books


async def fetch_many_authors(
    base_url: str, author_ids: Sequence[int], *, max_concurrency: int = 3,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[int, list[dict[str, Any]]]:
    """Паралельно отримує книги кількох авторів: Task + gather + Semaphore."""
    semaphore = asyncio.Semaphore(max_concurrency)
    async with httpx.AsyncClient(base_url=base_url, timeout=DEFAULT_TIMEOUT,
                                 transport=transport) as client:
        tasks = [asyncio.create_task(fetch_author_books(client, a_id, semaphore))
                 for a_id in author_ids]
        results = await asyncio.gather(*tasks, return_exceptions=True)
    collected: dict[int, list[dict[str, Any]]] = {}
    for author_id, result in zip(author_ids, results, strict=True):
        if isinstance(result, BaseException):
            logger.error("Author %s: %s", author_id, result)
        else:
            collected[result[0]] = result[1]
    return collected


class HttpExternalCatalog:
    """Реалізація ExternalCatalog (ЛР6) поверх іншого Book Catalog API."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def fetch_books(self, author: str) -> list[BookPayload]:
        try:
            books = await get_json_with_retry(self._client, "/books", params={"author": author})
        except ApiUnavailableError as error:
            raise ConnectionError(str(error)) from error
        return [
            BookPayload(isbn=b["isbn"], title=b["title"], author=b["author"], year=b["year"],
                        pages=b["pages"])
            for b in books if b["isbn"]
        ]


async def _demo(base_url: str, author_ids: list[int]) -> None:
    for limit in (1, len(author_ids)):
        start = time.perf_counter()
        result = await fetch_many_authors(base_url, author_ids, max_concurrency=limit)
        elapsed = time.perf_counter() - start
        print(f"Semaphore({limit}): {len(result)} авторів за {elapsed:.3f} с")
    for author_id, books in sorted(result.items()):
        titles = ", ".join(book["title"] for book in books) or "—"
        print(f"  автор #{author_id}: {titles}")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    base_url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    ids = [int(x) for x in sys.argv[2:]] or [1, 2, 3, 4]
    asyncio.run(_demo(base_url, ids))


if __name__ == "__main__":
    main()
