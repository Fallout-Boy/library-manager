# Library Manager

Навчальний проєкт з дисципліни «Професійний Python».
Варіант 2 — система обліку книг.

## Description

Консольний застосунок для ведення каталогу книг: додавання книги,
пошук за ISBN, автором і назвою, фільтрація за роком видання,
визначення найбільшої книги та статистика каталогу.

## Requirements

Python 3.11+, PyYAML (встановлюється автоматично)

## Installation

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e .
```

## Run

```bash
python -m library_manager.main
```

або

```bash
library-manager
```

Приклад запуску:

```
Каталог бібліотеки
------------------------------------------------------------------------------
9789660315105  Кобзар                 Тарас Шевченко          2019    704
...
Кількість книг: 7
Загальна кількість сторінок: 2932
Найбільша книга: Fluent Python (Luciano Ramalho, 2022), 1012 с.
```

## Project structure

- `src/library_manager/models.py` — data model `Book`.
- `src/library_manager/exceptions.py` — власні exceptions.
- `src/library_manager/services.py` — business logic.
- `src/library_manager/main.py` — application entry point і консольне меню.
- `src/library_manager/processing/` — модуль обробки структурованих даних (ЛР2):
  `data.py`, `processors.py`, `analytics.py`, `decorators.py`, `benchmark.py`, `main.py`.

```bash
python -m library_manager.processing.main        # демонстрація
python -m library_manager.processing.benchmark   # list vs dict benchmark
```

### Потоковий конвеєр (ЛР3)

`src/library_manager/streaming/` — lazy pipeline обробки великого CSV-каталогу:
`readers.py → parsers.py → filters.py → transformations.py → batches.py / analytics.py`.

```bash
python -m library_manager.streaming.main                    # демонстрація на data/books.csv
python -m library_manager.streaming.generate_data 100000    # великий тестовий файл
python -m library_manager.streaming.experiment              # eager vs lazy (час, пам'ять)
```

### Об'єктна модель (ЛР4)

`src/library_manager/domain/` — типізована модель предметної області:
value objects (`ISBN`, `PublicationInfo`), entities (`Author`, `Book`, `EBook`),
колекції (`BookCatalog`, `LibraryRegistry`), generic repository, Protocols,
TypedDict DTO та сервіси `LibraryService` / `ReportService`.

```bash
python -m library_manager.domain.main                 # демонстраційний сценарій
python -m library_manager.domain.design_experiment    # DI, inheritance vs composition
python -m pip install -e ".[dev]"
mypy src                                               # static type checking (strict)
```

### Імпорт / експорт і конфігурація (ЛР5)

`src/library_manager/importer/` — надійний модуль CSV → JSON:
YAML configuration (`config.yaml`), власна exception hierarchy, exception chaining,
streaming CSV reader, validation (ISBN-13, назва, автор, рік, сторінки),
strict/tolerant mode, logging у `logs/importer.log`, atomic export у JSON або JSON Lines.

```bash
python -m library_manager.importer.main                                   # config.yaml
python -m library_manager.importer.main --config configs/experiments/strict.yaml
python -m library_manager.importer.experiments prepare|memory|chaining|atomic
```

### Тестування (ЛР6)

`tests/` — automated test suite на pytest: `tests/unit` (models, validation, services, Mock/AsyncMock)
та `tests/integration` (CSV → validation → JSON, configuration, SQLite). Експерименти — `experiments/lab6/`.

```bash
python -m pip install -e ".[test]"
python -m pytest -v
python -m pytest --cov --cov-report=term-missing --cov-report=html   # coverage ≥ 80 %, branch coverage
```

### База даних (ЛР7)

`src/library_manager/persistence/` — SQLite + SQLAlchemy ORM: таблиці `authors` 1 ─ * `books`,
`AuthorRepository`, `BookRepository`, транзакції (`CatalogService.add_author_with_books`), DB-API запит.
Міграції Alembic — `migrations/` (0001 — таблиці, 0002 — поле `isbn`).

```bash
alembic upgrade head                              # створити / оновити library.db
python -m library_manager.persistence.main        # демонстрація CRUD, транзакції, rollback
python -m pytest tests/integration/test_persistence.py -v
```

### REST API (ЛР8)

`src/library_manager/api/` — FastAPI: `schemas.py` (Pydantic-моделі запитів і відповідей),
`app.py` (endpoints `/books`, `/authors`, статистика, DI сесії БД, коди 201/204/404/409/422),
`client.py` (async-клієнт на httpx: Semaphore, timeout, retry з exponential backoff).

```bash
alembic upgrade head
uvicorn library_manager.api.app:create_app --factory --reload   # http://127.0.0.1:8000/docs
python -m library_manager.api.client http://127.0.0.1:8000 1 2 3 # паралельні запити до API
python -m pytest tests/api -v
```

### Продуктивність і паралельність (ЛР9)

`src/library_manager/performance/` — профілювання та оптимізація каталогу 10 000–300 000 книг:
`analytics.py` (baseline на Python-циклах, нечіткий пошук за автором, статистика авторів),
`parallel.py` (Thread, ThreadPoolExecutor, multiprocessing.Process, ProcessPoolExecutor, Lock),
`vectorized.py` (NumPy), `caching.py` (lru_cache + invalidation), `profiling.py` (cProfile, tracemalloc).
Експерименти — `benchmarks/`, результати — `benchmarks/results/*.csv`.

```bash
python -m library_manager.performance.profiling cpu --size 300000     # cProfile, bottleneck
python -m library_manager.performance.profiling memory --size 300000  # tracemalloc, peak memory
python -m library_manager.performance.main                            # threads, race condition, caching
python benchmarks/run_benchmarks.py                                   # benchmark-таблиці + CSV
python -m pytest tests/unit/test_performance.py -v
```

## Author

Student: Великочоловік М. А.
Group: Феп-31
