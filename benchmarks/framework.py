"""Мінімальний benchmark framework: повтори, середнє/медіана, speedup, peak memory, CSV."""

from __future__ import annotations

import csv
import statistics
import tracemalloc
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from time import perf_counter
from typing import Any

MB = 1024 * 1024


@dataclass
class Measurement:
    experiment: str
    dataset: int | str
    method: str
    workers: int | str
    runs: list[float]
    peak_mb: float | None = None
    speedup: float = 1.0
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def mean(self) -> float:
        return statistics.mean(self.runs)

    @property
    def median(self) -> float:
        return statistics.median(self.runs)


def measure(
    function: Callable[..., Any], *args: Any, repeats: int = 5, warmup: bool = True, **kwargs: Any
) -> tuple[list[float], Any]:
    """Час кожного з repeats запусків (perf_counter); warmup-запуск не враховується."""
    result = function(*args, **kwargs) if warmup else None
    times = []
    for _ in range(repeats):
        start = perf_counter()
        result = function(*args, **kwargs)
        times.append(perf_counter() - start)
    return times, result


def peak_memory_mb(function: Callable[..., Any], *args: Any, **kwargs: Any) -> float:
    """Додатковий peak пам'яті одного виклику (лише поточний процес)."""
    tracemalloc.start()
    function(*args, **kwargs)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak / MB


def speedup(baseline: float, optimized: float) -> float:
    return baseline / optimized


def print_table(rows: list[Measurement]) -> None:
    width = max(9, *(len(str(row.dataset)) for row in rows))
    print(
        f"{'Dataset':>{width}} {'Method':26} {'Workers':>7} "
        + " ".join(f"{'Run ' + str(i):>8}" for i in range(1, 6))
        + f" {'Mean, s':>9} {'Peak MB':>8} {'Speedup':>8}"
    )
    experiment = None
    for row in rows:
        if len({r.experiment for r in rows}) > 1 and row.experiment != experiment:
            experiment = row.experiment
            print(f"-- {experiment}")
        runs = " ".join(f"{value:8.4f}" for value in row.runs[:5]) + " " * 9 * (5 - len(row.runs[:5]))
        peak = f"{row.peak_mb:8.2f}" if row.peak_mb is not None else f"{'–':>8}"
        print(
            f"{row.dataset!s:>{width}} {row.method:26} {row.workers!s:>7} {runs} {row.mean:9.4f} {peak} "
            f"{row.speedup:7.2f}x"
        )


def save_csv(rows: list[Measurement], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "experiment",
                "dataset",
                "method",
                "workers",
                "run_1",
                "run_2",
                "run_3",
                "run_4",
                "run_5",
                "mean_s",
                "median_s",
                "peak_memory_mb",
                "speedup",
            ]
        )
        for row in rows:
            runs = [f"{value:.6f}" for value in row.runs] + [""] * (5 - len(row.runs))
            writer.writerow(
                [
                    row.experiment,
                    row.dataset,
                    row.method,
                    row.workers,
                    *runs[:5],
                    f"{row.mean:.6f}",
                    f"{row.median:.6f}",
                    "" if row.peak_mb is None else f"{row.peak_mb:.2f}",
                    f"{row.speedup:.2f}",
                ]
            )
