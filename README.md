# Book Catalog

[![CI](https://github.com/Fallout-Boy/library-manager/actions/workflows/ci.yml/badge.svg)](https://github.com/Fallout-Boy/library-manager/actions/workflows/ci.yml)

Система обліку книг — наскрізний проєкт дисципліни «Професійний Python» (варіант 2).
Python-пакет `book-catalog` (модуль `book_catalog`), версія 1.0.0.

## Можливості

- додавання книг (назва, автор, рік видання, кількість сторінок, ISBN);
- пошук за автором (зокрема нечіткий — з помилками в запиті), фільтрація за роком;
- найбільша книга, середня кількість сторінок, статистика авторів;
- REST API на FastAPI з документацією OpenAPI (`/docs`);
- SQLite + SQLAlchemy ORM, міграції Alembic;
- імпорт CSV та експорт JSON / JSON Lines із validation;
- профілювання й оптимізація аналітики (NumPy, multiprocessing, caching);
- tests (pytest, coverage ≥ 80 %), ruff, mypy (strict), Docker, GitHub Actions CI.

## Архітектура

```
Client ──HTTP──▶ FastAPI (book_catalog.api) ──▶ CatalogService ──▶ Repositories ──▶ SQLite
                         │                          (persistence)        (SQLAlchemy)
                         └── Pydantic schemas, /health, Settings (environment variables)
```

```
src/book_catalog/
├── config.py        # Settings: DATABASE_URL, APP_ENV, LOG_LEVEL, HOST, PORT
├── server.py        # entry point `book-catalog` (uvicorn)
├── api/             # FastAPI app, schemas, async HTTP client           (ЛР8, ЛР10)
├── persistence/     # SQLAlchemy models, repositories, transactions      (ЛР7)
├── performance/     # profiling, threads/processes, NumPy, caching        (ЛР9)
├── domain/          # domain model, services                              (ЛР4)
├── importer/        # CSV import, JSON export, YAML config                (ЛР5)
├── streaming/       # lazy pipeline для великих CSV                       (ЛР3)
├── processing/      # функціональна обробка даних                         (ЛР2)
└── models.py, services.py, main.py                                        (ЛР1)
tests/               # unit, integration, api
migrations/          # Alembic
benchmarks/          # експерименти продуктивності та результати (CSV)
Dockerfile, .dockerignore, .env.example, .github/workflows/ci.yml
```

## Встановлення

Потрібен Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev,test]"
```

Встановлення готового пакета:

```bash
python -m build                        # dist/book_catalog-1.0.0-py3-none-any.whl і .tar.gz
pip install dist/book_catalog-1.0.0-py3-none-any.whl
```

## Конфігурація

Усі налаштування передаються через environment variables (або файл `.env`, який не додається в Git).
Шаблон — `.env.example`:

| Змінна         | За замовчуванням         | Опис                                   |
|----------------|--------------------------|----------------------------------------|
| `DATABASE_URL` | `sqlite:///library.db`   | URL бази даних SQLAlchemy              |
| `APP_ENV`      | `development`            | `development` / `test` / `production` (також `ENVIRONMENT`) |
| `LOG_LEVEL`    | `INFO`                   | `DEBUG`, `INFO`, `WARNING`, `ERROR`    |
| `HOST`, `PORT` | `127.0.0.1`, `8000`      | адреса сервера                         |

```bash
cp .env.example .env
export LOG_LEVEL=DEBUG                  # PowerShell: $env:LOG_LEVEL="DEBUG"
```

Secrets (паролі, токени, ключі) у коді, README, Dockerfile та Git не зберігаються. Для SQLite вони
не потрібні; для іншої БД пароль передається лише у `DATABASE_URL` через оточення або GitHub Secrets.

## Локальний запуск

```bash
alembic upgrade head                    # створити / оновити схему БД
book-catalog                            # або: uvicorn book_catalog.api.app:create_app --factory --reload
```

- API: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs, ReDoc: `/redoc`, schema: `/openapi.json`
- Health: http://127.0.0.1:8000/health

## Docker

```bash
docker build -t book-catalog:1.0.0 .
docker run -d --name book-catalog -p 8000:8000 \
  -e APP_ENV=production -e LOG_LEVEL=INFO \
  -v book_data:/app/data \
  book-catalog:1.0.0
curl http://localhost:8000/health
```

Image збирається у два етапи (multi-stage: wheel → runtime), застосунок працює від non-root користувача
`appuser`, SQLite-база зберігається у volume `/app/data` (`DATABASE_URL=sqlite:////app/data/books.db`).

## REST API

| Метод  | Endpoint                    | Опис                                        |
|--------|-----------------------------|---------------------------------------------|
| GET    | `/health`                   | стан застосунку і БД                        |
| GET    | `/books`                    | список книг: `author`, `year_from`, `year_to`, `sort`, `limit`, `offset` |
| POST   | `/books`                    | додати книгу (201; 409 — дублікат ISBN; 422 — validation) |
| GET    | `/books/{id}`               | книга за id (404, якщо немає)               |
| PATCH  | `/books/{id}`               | часткове оновлення                          |
| DELETE | `/books/{id}`               | видалення (204)                             |
| GET    | `/books/statistics`         | кількість, середня кількість сторінок, найбільша книга |
| GET    | `/authors`                  | автори                                      |
| POST   | `/authors`                  | додати автора                               |
| GET    | `/authors/{id}/books`       | книги автора                                |
| GET    | `/authors/summary?ids=1&ids=2` | паралельна статистика авторів (asyncio) |

```bash
curl -X POST http://127.0.0.1:8000/books -H "Content-Type: application/json" \
  -d '{"title": "Кобзар", "author": "Тарас Шевченко", "year": 2019, "pages": 704}'
curl "http://127.0.0.1:8000/books?author=шевченко&sort=year"
```

## Tests і якість коду

```bash
pytest -v                               # unit, integration та API tests
pytest --cov --cov-report=term-missing  # coverage (branch, поріг 80 %)
ruff check .                            # lint
ruff format --check .                   # форматування
mypy src                                # type checking (strict)
```

## CI/CD

`.github/workflows/ci.yml` запускається на кожен push у `main` і pull request:
ruff check → ruff format --check → mypy → pytest → `python -m build` (wheel + sdist) →
`docker build` → запуск контейнера і перевірка `/health`.

## Демонстрація (варіант 2)

1. `pytest -v`, `ruff check .`, `mypy src` — усе зелене.
2. `python -m build` → `dist/` містить wheel і sdist.
3. `docker build -t book-catalog:1.0.0 .` і `docker run ...` (див. вище).
4. `GET /health` → `{"status": "ok", "environment": "production", ...}`.
5. У Swagger UI додати кілька книг (`POST /books`), знайти книги автора
   (`GET /books?author=франко`), відфільтрувати за роком (`year_from`, `year_to`),
   переглянути найбільшу книгу та середню кількість сторінок (`GET /books/statistics`).
6. Показати успішний pipeline у вкладці GitHub Actions.

## Попередні лабораторні роботи

```bash
book-catalog-demo                                   # ЛР1: консольний каталог
python -m book_catalog.processing.main              # ЛР2: функціональна обробка
python -m book_catalog.streaming.main               # ЛР3: lazy pipeline
python -m book_catalog.domain.main                  # ЛР4: domain model
python -m book_catalog.importer.main                # ЛР5: CSV → JSON, config.yaml
python -m book_catalog.persistence.main             # ЛР7: CRUD, транзакції, rollback
python -m book_catalog.api.client http://127.0.0.1:8000 1 2 3   # ЛР8: async client
python -m book_catalog.performance.profiling cpu    # ЛР9: cProfile
python benchmarks/run_benchmarks.py                 # ЛР9: benchmarks → benchmarks/results/
```

## Author

Student: Великочоловік М. А.
Group: Феп-31
