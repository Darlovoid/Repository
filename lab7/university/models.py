from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, ClassVar


class UserRole(Enum):
    """Роль пользователя университета."""

    STUDENT = "student"
    TEACHER = "teacher"


@dataclass
class Person:
    """Базовая сущность предметной области."""

    id: int
    full_name: str
    email: str


@dataclass
class Student(Person):
    """Студент — специализированная сущность."""

    group: str = ""
    enrolled_course_ids: list[int] = field(default_factory=list)
    role: ClassVar[UserRole] = UserRole.STUDENT

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Student":
        return cls(
            id=int(data["id"]),
            full_name=str(data["full_name"]),
            email=str(data["email"]),
            group=str(data.get("group", "")),
            enrolled_course_ids=[
                int(item) for item in data.get("enrolled_course_ids", [])
            ],
        )


@dataclass
class Teacher(Person):
    """Преподаватель — специализированная сущность."""

    department: str = ""
    position: str = ""
    role: ClassVar[UserRole] = UserRole.TEACHER

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Teacher":
        return cls(
            id=int(data["id"]),
            full_name=str(data["full_name"]),
            email=str(data["email"]),
            department=str(data.get("department", "")),
            position=str(data.get("position", "")),
        )


@dataclass
class Course:
    """Учебный курс."""

    id: int
    title: str
    credits: int
    teacher_id: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Course":
        teacher_id = data.get("teacher_id")
        return cls(
            id=int(data["id"]),
            title=str(data["title"]),
            credits=int(data["credits"]),
            teacher_id=int(teacher_id) if teacher_id is not None else None,
        )


@dataclass
class Grade:
    """Оценка студента по курсу."""

    id: int
    student_id: int
    course_id: int
    value: int
    comment: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Grade":
        return cls(
            id=int(data["id"]),
            student_id=int(data["student_id"]),
            course_id=int(data["course_id"]),
            value=int(data["value"]),
            comment=str(data.get("comment", "")),
        )
