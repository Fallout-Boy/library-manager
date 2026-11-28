"""Decorators модуля обробки даних."""

from collections import deque
from collections.abc import Callable
from functools import wraps
from time import perf_counter
from typing import Any

# deque з обмеженою довжиною: історія 5 останніх operations.
operation_history: deque[str] = deque(maxlen=5)


def measure_time(func: Callable[..., Any]) -> Callable[..., Any]:
    """Виводить час виконання функції."""

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = perf_counter()
        result = func(*args, **kwargs)
        elapsed = perf_counter() - start
        print(f"[measure_time] {func.__name__}: {elapsed:.8f} s")
        return result

    return wrapper


def track_operation(func: Callable[..., Any]) -> Callable[..., Any]:
    """Додає назву викликаної функції до історії operations."""

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        operation_history.append(func.__name__)
        return func(*args, **kwargs)

    return wrapper
