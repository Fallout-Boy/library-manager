"""Fixtures для API tests: окрема тестова SQLite і in-process HTTP client."""

from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI

from book_catalog.api.app import create_app


@pytest.fixture
def app(tmp_path: Path) -> Iterator[FastAPI]:
    app = create_app(f"sqlite:///{tmp_path / 'api_test.db'}")
    yield app
    app.state.engine.dispose()  # teardown: ASGITransport не запускає lifespan


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)  # запити йдуть у застосунок без мережі
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
async def seeded(client: httpx.AsyncClient) -> httpx.AsyncClient:
    books = [
        {"title": "Кобзар", "author": "Тарас Шевченко", "year": 2019, "pages": 704, "isbn": "9789660315105"},
        {"title": "Захар Беркут", "author": "Іван Франко", "year": 2018, "pages": 224},
        {"title": "Лис Микита", "author": "Іван Франко", "year": 2016, "pages": 176},
        {
            "title": "Fluent Python",
            "author": "Luciano Ramalho",
            "year": 2022,
            "pages": 1012,
            "isbn": "9781492056355",
        },
    ]
    for book in books:
        assert (await client.post("/books", json=book)).status_code == 201
    return client
