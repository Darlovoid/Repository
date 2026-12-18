from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Student:
    """Студент. Средний балл вычисляется из таблицы student_subjects."""

    id: int
    full_name: str
    group: str
    course: int
    average_grade: float
    email: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class Subject:
    id: int
    name: str
    credits: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class Enrollment:
    subject_id: int
    subject_name: str
    grade: int
    credits: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class Lesson:
    id: int
    weekday: str
    start_time: str
    room: str
    teacher: str
    subject: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
