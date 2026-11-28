"""Threading, multiprocessing та synchronization для аналітики каталогу (ЛР9).

Усі паралельні версії побудовані за схемою map/reduce:
каталог -> частини -> часткові агрегати (у потоках/процесах) -> об'єднання -> AuthorStats.
"""

from __future__ import annotations

import csv
import json
import multiprocessing as mp
import time
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from threading import Lock, Thread

from library_manager.models import Book
from library_manager.performance.analytics import (
    Aggregate,
    AuthorStats,
    finalize_aggregates,
    fuzzy_search_by_author,
    merge_aggregates,
    partial_author_aggregates,
    split_into_chunks,
    to_records,
)


# ---------------- CPU-bound: статистика авторів ----------------
def author_statistics_sequential(books: Sequence[Book]) -> dict[str, AuthorStats]:
    """Та сама map/reduce-схема в одному потоці — еталон для паралельних версій."""
    return finalize_aggregates(partial_author_aggregates(to_records(books)))


def author_statistics_threads(books: Sequence[Book], workers: int = 4) -> dict[str, AuthorStats]:
    """ThreadPoolExecutor: потоки ділять один GIL, тому CPU-bound код не прискорюється."""
    chunks = split_into_chunks(to_records(books), workers)
    total: dict[str, Aggregate] = {}
    with ThreadPoolExecutor(max_workers=workers) as executor:
        for partial in executor.map(partial_author_aggregates, chunks):
            merge_aggregates(total, partial)
    return finalize_aggregates(total)


def author_statistics_processes(books: Sequence[Book], workers: int = 4,
                                chunks_per_worker: int = 1) -> dict[str, AuthorStats]:
    """ProcessPoolExecutor: кожен процес має власний інтерпретатор і власний GIL."""
    chunks = split_into_chunks(to_records(books), workers * chunks_per_worker)
    total: dict[str, Aggregate] = {}
    with ProcessPoolExecutor(max_workers=workers) as executor:
        for partial in executor.map(partial_author_aggregates, chunks):
            merge_aggregates(total, partial)
    return finalize_aggregates(total)


def author_statistics_manual_threads(books: Sequence[Book], workers: int = 4) -> dict[str, AuthorStats]:
    """threading.Thread: потоки зливають результати у СПІЛЬНИЙ словник — потрібен Lock."""
    total: dict[str, Aggregate] = {}
    total_lock = Lock()

    def worker(chunk: Sequence[tuple[str, int]]) -> None:
        partial = partial_author_aggregates(chunk)  # обчислення — без блокування
        with total_lock:  # критична секція: лише злиття у спільний стан
            merge_aggregates(total, partial)

    threads = [Thread(target=worker, args=(chunk,), name=f"stats-{index}")
               for index, chunk in enumerate(split_into_chunks(to_records(books), workers))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return finalize_aggregates(total)


def _process_worker(chunk: Sequence[tuple[str, int]], queue: mp.Queue[dict[str, Aggregate]]) -> None:
    queue.put(partial_author_aggregates(chunk))


def author_statistics_multiprocessing(books: Sequence[Book], workers: int = 2) -> dict[str, AuthorStats]:
    """multiprocessing.Process + Queue: результати повертаються з процесів через чергу."""
    queue: mp.Queue[dict[str, Aggregate]] = mp.Queue()
    chunks = split_into_chunks(to_records(books), workers)
    processes = [mp.Process(target=_process_worker, args=(chunk, queue)) for chunk in chunks]
    for process in processes:
        process.start()
    total: dict[str, Aggregate] = {}
    for _ in processes:  # спочатку читаємо чергу, потім join (інакше можливий deadlock)
        merge_aggregates(total, queue.get())
    for process in processes:
        process.join()
    return finalize_aggregates(total)


# ---------------- synchronization: race condition і Lock ----------------
class ProcessedCounter:
    """Лічильник оброблених книг, який змінюють кілька потоків."""

    def __init__(self, use_lock: bool = True) -> None:
        self.value = 0
        self._lock = Lock() if use_lock else None

    def increment(self) -> None:
        if self._lock is None:
            current = self.value  # read
            time.sleep(0)  # перемикання потоку між read і write (розширене вікно гонки)
            self.value = current + 1  # write: може перезаписати чужий інкремент
            return
        with self._lock:
            current = self.value
            time.sleep(0)
            self.value = current + 1


def count_processed(threads: int, increments: int, use_lock: bool) -> int:
    counter = ProcessedCounter(use_lock)

    def work() -> None:
        for _ in range(increments):
            counter.increment()

    workers = [Thread(target=work) for _ in range(threads)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    return counter.value


# ---------------- I/O-bound: читання кількох файлів каталогу ----------------
def save_catalog_parts(books: Sequence[Book], directory: Path, parts: int = 8) -> list[Path]:
    """Розбиває каталог на parts файлів: парні — JSON, непарні — CSV."""
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for index, chunk in enumerate(split_into_chunks(books, parts)):
        rows = [{"isbn": b.isbn, "title": b.title, "author": b.author, "year": b.year, "pages": b.pages}
                for b in chunk]
        if index % 2 == 0:
            path = directory / f"catalog_{index:02d}.json"
            path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        else:
            path = directory / f"catalog_{index:02d}.csv"
            with path.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        paths.append(path)
    return paths


def load_catalog_file(path: Path, latency: float = 0.0) -> list[Book]:
    """Читання однієї частини; latency моделює мережеве сховище (NFS, S3, HTTP)."""
    if latency:
        time.sleep(latency)  # очікування I/O: GIL звільняється
    if path.suffix == ".json":
        rows = json.loads(path.read_text(encoding="utf-8"))
    else:
        with path.open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
    return [Book(row["isbn"], row["title"], row["author"], int(row["year"]), int(row["pages"]))
            for row in rows]


def load_files_sequential(paths: Sequence[Path], latency: float = 0.0) -> list[Book]:
    books: list[Book] = []
    for path in paths:
        books.extend(load_catalog_file(path, latency))
    return books


def load_files_threads(paths: Sequence[Path], workers: int = 8, latency: float = 0.0) -> list[Book]:
    books: list[Book] = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        for part in executor.map(lambda path: load_catalog_file(path, latency), paths):
            books.extend(part)  # map зберігає порядок файлів
    return books


# ---------------- CPU-bound: нечіткий пошук за автором ----------------
def _fuzzy_chunk(args: tuple[Sequence[Book], str, int]) -> list[Book]:
    chunk, query, max_distance = args
    return fuzzy_search_by_author(chunk, query, max_distance)


def fuzzy_search_threads(books: Sequence[Book], query: str, max_distance: int = 2,
                         workers: int = 4) -> list[Book]:
    jobs = [(chunk, query, max_distance) for chunk in split_into_chunks(books, workers)]
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return [book for part in executor.map(_fuzzy_chunk, jobs) for book in part]


def fuzzy_search_processes(books: Sequence[Book], query: str, max_distance: int = 2,
                           workers: int = 4) -> list[Book]:
    jobs = [(chunk, query, max_distance) for chunk in split_into_chunks(books, workers)]
    with ProcessPoolExecutor(max_workers=workers) as executor:
        return [book for part in executor.map(_fuzzy_chunk, jobs) for book in part]
