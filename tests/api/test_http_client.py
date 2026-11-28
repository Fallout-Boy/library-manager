"""Tests асинхронного HTTPX client: retry, timeout, Semaphore (mock HTTP service)."""

import asyncio

import httpx
import pytest

from book_catalog.api.client import (
    ApiUnavailableError,
    HttpExternalCatalog,
    fetch_many_authors,
    get_json_with_retry,
)


async def test_retry_after_server_errors() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(503) if calls < 3 else httpx.Response(200, json={"ok": True})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://x") as client:
        assert await get_json_with_retry(client, "/books", backoff=0.001) == {"ok": True}
    assert calls == 3


async def test_timeout_gives_up_after_retries() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("too slow", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://x") as client:
        with pytest.raises(ApiUnavailableError) as exc_info:
            await get_json_with_retry(client, "/books", retries=2, backoff=0.001)
    assert isinstance(exc_info.value.__cause__, httpx.ReadTimeout)


async def test_client_error_is_not_retried() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(404, json={"detail": "not found"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://x") as client:
        with pytest.raises(httpx.HTTPStatusError):
            await get_json_with_retry(client, "/books/9")
    assert calls == 1


async def test_semaphore_limits_concurrency() -> None:
    active = peak = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.01)
        active -= 1
        author_id = int(request.url.path.split("/")[2])
        return httpx.Response(200, json=[{"title": f"Book {author_id}"}])

    result = await fetch_many_authors(
        "http://x", [1, 2, 3, 4, 5, 6], max_concurrency=2, transport=httpx.MockTransport(handler)
    )

    assert sorted(result) == [1, 2, 3, 4, 5, 6]
    assert peak == 2


async def test_external_catalog_over_http() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["author"] == "Франко"
        return httpx.Response(
            200,
            json=[
                {
                    "id": 1,
                    "title": "Захар Беркут",
                    "author": "Іван Франко",
                    "author_id": 1,
                    "year": 2018,
                    "pages": 224,
                    "isbn": "9786175850237",
                },
                {
                    "id": 2,
                    "title": "Без ISBN",
                    "author": "Іван Франко",
                    "author_id": 1,
                    "year": 2016,
                    "pages": 176,
                    "isbn": None,
                },
            ],
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://x") as client:
        payloads = await HttpExternalCatalog(client).fetch_books("Франко")

    assert [p["isbn"] for p in payloads] == ["9786175850237"]
