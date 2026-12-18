from dataclasses import dataclass, field
from enum import Enum
from typing import ClassVar


class UserRole(Enum):
    STUDENT = "student"
    TEACHER = "teacher"


class GradingMode(Enum):
    STANDARD = "standard"
    RATING = "rating"
    PASS_FAIL = "pass_fail"


class EventType(Enum):
    GRADE_ASSIGNED = "grade_assigned"
    GRADE_UPDATED = "grade_updated"


@dataclass(frozen=True, slots=True)
class Student:
    id: int
    full_name: str
    email: str
    group: str
    course_ids: list[int] = field(default_factory=list)
    role: ClassVar[UserRole] = UserRole.STUDENT


@dataclass(frozen=True, slots=True)
class Teacher:
    id: int
    full_name: str
    email: str
    department: str
    position: str = "Преподаватель"
    role: ClassVar[UserRole] = UserRole.TEACHER


@dataclass(frozen=True, slots=True)
class Course:
    id: int
    title: str
    credits: int
    teacher_id: int | None = None


@dataclass(frozen=True, slots=True)
class GradeResult:
    mode: GradingMode
    raw_grade: int
    text: str
    passed: bool
    score: int | None = None


@dataclass(frozen=True, slots=True)
class Grade:
    id: int
    student_id: int
    course_id: int
    value: int
    mode: GradingMode
    result_text: str
    passed: bool
    score: int | None
    graded_at: str


@dataclass(frozen=True, slots=True)
class GradeEvent:
    event_type: EventType
    student: Student
    course: Course
    grade: Grade
    result: GradeResult
