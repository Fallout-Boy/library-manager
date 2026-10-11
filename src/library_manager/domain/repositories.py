"""Generic repository."""

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from library_manager.domain.protocols import HasId

T = TypeVar("T", bound=HasId)  # bound TypeVar: лише типи з атрибутом id


class Repository(ABC, Generic[T]):
    """Repository abstraction (ABC + Generic)."""

    @abstractmethod
    def add(self, item: T) -> None: ...

    @abstractmethod
    def get(self, item_id: str) -> T | None: ...

    @abstractmethod
    def all(self) -> list[T]: ...

    @abstractmethod
    def remove(self, item_id: str) -> bool: ...


class InMemoryRepository(Repository[T]):
    """Parameterized generic repository: InMemoryRepository[Book], ..."""

    def __init__(self) -> None:
        self._items: dict[str, T] = {}

    def add(self, item: T) -> None:
        self._items[item.id] = item

    def get(self, item_id: str) -> T | None:
        return self._items.get(item_id)

    def all(self) -> list[T]:
        return list(self._items.values())

    def remove(self, item_id: str) -> bool:
        return self._items.pop(item_id, None) is not None

    def __len__(self) -> int:
        return len(self._items)
