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

## Author

Student: Великочоловік М. А.
Group: Феп-31
