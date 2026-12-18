import json
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any, Callable, Generic, Protocol, TypeVar

from .exceptions import DuplicateError, NotFoundError, RepositoryError


class HasId(Protocol):
    id: int


T = TypeVar("T", bound=HasId)


class InMemoryRepository(Generic[T]):
    """Хранилище сущностей в памяти процесса."""

    def __init__(self) -> None:
        self._items: dict[int, T] = {}
        self._next_id = 1

    def get(self, entity_id: int) -> T | None:
        return self._items.get(entity_id)

    def get_all(self) -> list[T]:
        return list(self._items.values())

    def add(self, entity: T) -> T:
        if entity.id > 0:
            if entity.id in self._items:
                raise DuplicateError(f"Сущность с ID {entity.id} уже существует")
            created = entity
            self._next_id = max(self._next_id, created.id + 1)
        else:
            created = replace(entity, id=self._next_id)
            self._next_id += 1

        self._items[created.id] = created
        self._on_change()
        return created

    def update(self, entity: T) -> T:
        if entity.id not in self._items:
            raise NotFoundError(f"Сущность с ID {entity.id} не найдена")
        self._items[entity.id] = entity
        self._on_change()
        return entity

    def delete(self, entity_id: int) -> bool:
        if entity_id not in self._items:
            return False
        del self._items[entity_id]
        self._on_change()
        return True

    def _on_change(self) -> None:
        """Хук для наследников, сохраняющих данные во внешнее хранилище."""


class JsonFileRepository(InMemoryRepository[T]):
    """JSON-файловое хранилище с тем же интерфейсом, что и InMemoryRepository.

    Может подставляться вместо InMemoryRepository без изменения сервисов —
    демонстрация принципа LSP и дополнительного задания лабораторной.
    """

    def __init__(
        self,
        path: str | Path,
        from_dict: Callable[[dict[str, Any]], T],
        to_dict: Callable[[T], dict[str, Any]] | None = None,
    ) -> None:
        super().__init__()
        self.path = Path(path)
        self._from_dict = from_dict
        self._to_dict = to_dict or asdict
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            items = [self._from_dict(item) for item in raw]
        except (ValueError, KeyError, TypeError) as error:
            raise RepositoryError(f"Не удалось прочитать {self.path}: {error}") from error

        self._items = {item.id: item for item in items}
        self._next_id = max(self._items, default=0) + 1

    def _on_change(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [self._to_dict(item) for item in self._items.values()]
        self.path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
