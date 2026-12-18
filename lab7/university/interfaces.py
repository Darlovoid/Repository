from typing import Protocol, Sequence, TypeVar

T = TypeVar("T")
T_co = TypeVar("T_co", covariant=True)


class ReadableRepository(Protocol[T_co]):
    """Специализированный интерфейс только для чтения (ISP)."""

    def get(self, entity_id: int) -> T_co | None: ...

    def get_all(self) -> list[T_co]: ...


class WritableRepository(Protocol[T]):
    """Специализированный интерфейс только для изменения (ISP)."""

    def add(self, entity: T) -> T: ...

    def update(self, entity: T) -> T: ...

    def delete(self, entity_id: int) -> bool: ...


class Repository(ReadableRepository[T], WritableRepository[T], Protocol[T]):
    """Полный интерфейс репозитория для сервисов, которым нужны обе операции."""


class Notifier(Protocol):
    """Абстракция канала уведомлений."""

    def send(self, recipient: str, subject: str, message: str) -> None: ...


class ReportFormatter(Protocol):
    """Абстракция форматирования отчёта."""

    def format(
        self,
        title: str,
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
    ) -> str: ...
