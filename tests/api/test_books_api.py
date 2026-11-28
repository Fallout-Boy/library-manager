"""API tests: REST endpoints каталогу книг."""

import httpx
import pytest

pytestmark = pytest.mark.integration


async def test_create_book_returns_201_and_json(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/books",
        json={
            "title": "Тіні забутих предків",
            "author": "Михайло Коцюбинський",
            "year": 2020,
            "pages": 160,
            "isbn": "978-966-03-9432-2",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["author"] == "Михайло Коцюбинський"
    assert body["isbn"] == "9789660394322"  # нормалізовано validator-ом


@pytest.mark.parametrize(
    ("field", "value"),
    [("pages", 0), ("year", 1449), ("year", 2027), ("title", ""), ("isbn", "9789660394320")],
)
async def test_invalid_book_returns_422(client: httpx.AsyncClient, field: str, value: object) -> None:
    payload = {"title": "Книга", "author": "Автор", "year": 2020, "pages": 100} | {field: value}
    response = await client.post("/books", json=payload)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == field


async def test_duplicate_isbn_returns_409(seeded: httpx.AsyncClient) -> None:
    response = await seeded.post(
        "/books",
        json={
            "title": "Кобзар 2",
            "author": "Тарас Шевченко",
            "year": 2020,
            "pages": 10,
            "isbn": "9789660315105",
        },
    )
    assert response.status_code == 409
    assert "не додано" in response.json()["detail"]


async def test_list_books_with_query_parameters(seeded: httpx.AsyncClient) -> None:
    response = await seeded.get("/books", params={"author": "франко", "sort": "year"})
    assert [b["title"] for b in response.json()] == ["Лис Микита", "Захар Беркут"]

    response = await seeded.get("/books", params={"year_from": 2018, "year_to": 2019, "sort": "pages"})
    assert [b["pages"] for b in response.json()] == [224, 704]

    page = await seeded.get("/books", params={"limit": 2, "offset": 2})
    assert [b["id"] for b in page.json()] == [3, 4]


async def test_get_book_by_id_and_404(seeded: httpx.AsyncClient) -> None:
    assert (await seeded.get("/books/1")).json()["title"] == "Кобзар"
    missing = await seeded.get("/books/999")
    assert missing.status_code == 404
    assert missing.json() == {"detail": "Book 999 not found"}


async def test_patch_updates_only_given_fields(seeded: httpx.AsyncClient) -> None:
    response = await seeded.patch("/books/2", json={"pages": 230})
    assert response.status_code == 200
    assert response.json()["pages"] == 230
    assert response.json()["title"] == "Захар Беркут"  # інші поля не змінилися
    assert (await seeded.patch("/books/2", json={})).status_code == 422
    assert (await seeded.patch("/books/999", json={"pages": 1})).status_code == 404


async def test_delete_book(seeded: httpx.AsyncClient) -> None:
    assert (await seeded.delete("/books/3")).status_code == 204
    assert (await seeded.get("/books/3")).status_code == 404
    assert (await seeded.delete("/books/3")).status_code == 404


async def test_statistics(seeded: httpx.AsyncClient) -> None:
    stats = (await seeded.get("/books/statistics")).json()
    assert stats["books"] == 4
    assert stats["average_pages"] == pytest.approx(529.0)
    assert stats["largest_book"]["title"] == "Fluent Python"


async def test_authors_endpoints(seeded: httpx.AsyncClient) -> None:
    authors = (await seeded.get("/authors")).json()
    franko = next(a for a in authors if a["name"] == "Іван Франко")
    books = (await seeded.get(f"/authors/{franko['id']}/books")).json()

    assert [b["year"] for b in books] == [2016, 2018]
    assert (await seeded.get("/authors/999/books")).status_code == 404
    created = await seeded.post("/authors", json={"name": "  Леся Українка "})
    assert created.status_code == 201 and created.json()["name"] == "Леся Українка"
    assert (await seeded.post("/authors", json={"name": "Леся Українка"})).status_code == 409


async def test_authors_summary_runs_concurrently(seeded: httpx.AsyncClient) -> None:
    response = await seeded.get("/authors/summary", params=[("ids", 1), ("ids", 2), ("ids", 99)])
    summaries = {s["author"]["name"]: s for s in response.json()}

    assert response.status_code == 200
    assert set(summaries) == {"Тарас Шевченко", "Іван Франко"}  # неіснуючий id пропущено
    assert summaries["Іван Франко"]["average_pages"] == pytest.approx(200.0)


async def test_openapi_documentation_available(client: httpx.AsyncClient) -> None:
    schema = (await client.get("/openapi.json")).json()
    assert schema["info"]["title"] == "Book Catalog API"
    assert {"/books", "/books/{book_id}", "/authors/{author_id}/books"} <= set(schema["paths"])
