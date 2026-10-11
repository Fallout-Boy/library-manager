"""Structural interfaces (Protocol)."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class HasId(Protocol):
    """Будь-який об'єкт з ідентифікатором id (structural typing)."""

    @property
    def id(self) -> str: ...


class Notifier(Protocol):
    """Notification abstraction: сервіс не знає, куди йдуть повідомлення."""

    def notify(self, message: str) -> None: ...
