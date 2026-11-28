"""Власні context managers."""

import logging
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from time import perf_counter
from typing import TextIO

logger = logging.getLogger(__name__)


@contextmanager
def logged_operation(operation: str) -> Iterator[None]:
    """Логує початок, тривалість і помилку operation."""
    logger.info("%s started", operation)
    start = perf_counter()
    try:
        yield
    except Exception:
        logger.error("%s failed after %.6f s", operation, perf_counter() - start)
        raise
    else:
        logger.info("%s finished in %.6f s", operation, perf_counter() - start)


@contextmanager
def atomic_write(path: Path) -> Iterator[TextIO]:
    """Transaction-like запис: спочатку у .tmp, після успіху — os.replace.

    При будь-якій помилці temporary file видаляється, а попередній
    output залишається неушкодженим.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        with temporary.open("w", encoding="utf-8") as file:
            yield file
        os.replace(temporary, path)  # атомарна заміна в межах однієї файлової системи
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
