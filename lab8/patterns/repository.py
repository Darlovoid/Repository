from dataclasses import replace
from typing import Generic, Protocol, TypeVar

from .exceptions import RepositoryError

T = TypeVar("T")


class HasId(Protocol):
    id: int


EntityT = TypeVar("EntityT", bound=HasId)


class Repository(Protocol[T]):
    """Интерфейс Repository (паттерн Repository)."""

    def add(self, entity: T) -> T: ...

    def get(self, entity_id: int) -> T | None: ...

    def get_all(self) -> list[T]: ...

    def update(self, entity: T) -> T: ...

    def delete(self, entity_id: int) -> bool: ...


class InMemoryRepository(Generic[EntityT]):
    """Хранилище сущностей в памяти."""

    def __init__(self) -> None:
        self._items: dict[int, EntityT] = {}
        self._next_id = 1

    def add(self, entity: EntityT) -> EntityT:
        if entity.id > 0:
            if entity.id in self._items:
                raise RepositoryError(f"Сущность с ID {entity.id} уже существует")
            created = entity
            self._next_id = max(self._next_id, created.id + 1)
        else:
            created = replace(entity, id=self._next_id)
            self._next_id += 1
        self._items[created.id] = created
        return created

    def get(self, entity_id: int) -> EntityT | None:
        return self._items.get(entity_id)

    def get_all(self) -> list[EntityT]:
        return list(self._items.values())

    def update(self, entity: EntityT) -> EntityT:
        if entity.id not in self._items:
            raise RepositoryError(f"Сущность с ID {entity.id} не найдена")
        self._items[entity.id] = entity
        return entity

    def delete(self, entity_id: int) -> bool:
        if entity_id not in self._items:
            return False
        del self._items[entity_id]
        return True
