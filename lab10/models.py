from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Student:
    """Модель студента — основная сущность предметной области «Университет»."""

    id: int
    full_name: str
    group: str
    course: int
    average_grade: float
    email: str

    def to_dict(self) -> dict[str, Any]:
        """Преобразовать модель в словарь для JSON-ответа."""
        return asdict(self)
