import re
import sqlite3
from dataclasses import replace
from typing import Any, Mapping

from exceptions import (
    DuplicateEmailError,
    EnrollmentNotFoundError,
    GroupNotFoundError,
    StudentNotFoundError,
    SubjectNotFoundError,
    ValidationError,
)
from models import Enrollment, Student, Subject
from repository import StudentRepository

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SORT_FIELDS = {"full_name", "group", "course", "average_grade", "email"}
STUDENT_FIELDS = ("full_name", "group", "course", "email")
MAX_COURSE = 6
MAX_GRADE = 5.0


class StudentService:
    """Бизнес-логика студентов и успеваемости."""

    def __init__(self, repository: StudentRepository) -> None:
        self.repository = repository

    # ------------------------------------------------------------------
    # Чтение
    # ------------------------------------------------------------------
    def get_student(self, student_id: int | str) -> Student:
        parsed_id = self._parse_id(student_id)
        student = self.repository.get_by_id(parsed_id)
        if student is None:
            raise StudentNotFoundError(
                f"Студент с ID {parsed_id} не найден",
                code="STUDENT_NOT_FOUND",
            )
        return student

    def list_students(
        self,
        group: str | None = None,
        course: int | str | None = None,
        min_grade: float | str | None = None,
        max_grade: float | str | None = None,
        sort_by: str | None = None,
        order: str | None = None,
    ) -> list[Student]:
        course_value = self._parse_course(course) if course is not None else None
        min_value = (
            self._parse_grade(min_grade, "min_grade")
            if min_grade is not None
            else None
        )
        max_value = (
            self._parse_grade(max_grade, "max_grade")
            if max_grade is not None
            else None
        )

        if min_value is not None and max_value is not None and min_value > max_value:
            raise ValidationError(
                "min_grade не может быть больше max_grade",
                code="INVALID_GRADE_RANGE",
            )

        group_value = None
        if group is not None:
            group_value = self._normalize_text(group, "group", max_length=30)

        sort_field = None
        if sort_by is not None:
            sort_field = sort_by.strip()
            if sort_field not in SORT_FIELDS:
                raise ValidationError(
                    "Допустимые поля сортировки: " + ", ".join(sorted(SORT_FIELDS)),
                    code="INVALID_SORT_FIELD",
                )

        sort_order = (order or "asc").strip().lower()
        if sort_order not in {"asc", "desc"}:
            raise ValidationError(
                "Параметр order должен принимать значение asc или desc",
                code="INVALID_SORT_ORDER",
            )

        return self.repository.get_all(
            group=group_value,
            course=course_value,
            min_grade=min_value,
            max_grade=max_value,
            sort_by=sort_field,
            order=sort_order,
        )

    def get_statistics(self) -> dict[str, object]:
        """Специализированный SQL-запрос: статистика успеваемости."""
        return self.repository.get_statistics()

    def get_all_subjects(self) -> list[Subject]:
        return self.repository.get_all_subjects()

    def get_student_subjects(self, student_id: int | str) -> list[Enrollment]:
        student = self.get_student(student_id)
        return self.repository.get_enrollments(student.id)

    # ------------------------------------------------------------------
    # Изменение
    # ------------------------------------------------------------------
    def create_student(self, data: Mapping[str, Any]) -> Student:
        values = self._validate_student_data(data, partial=False)
        group_id = self._require_group(str(values["group"]))
        self._ensure_email_is_free(str(values["email"]))

        student = Student(
            id=0,
            full_name=str(values["full_name"]),
            group=str(values["group"]),
            course=int(values["course"]),
            average_grade=0.0,
            email=str(values["email"]),
        )
        try:
            return self.repository.create(student, group_id)
        except sqlite3.IntegrityError as error:
            raise self._translate_integrity_error(error) from error

    def update_student(self, student_id: int | str, data: Mapping[str, Any]) -> Student:
        current = self.get_student(student_id)
        values = self._validate_student_data(data, partial=False)
        group_id = self._require_group(str(values["group"]))
        self._ensure_email_is_free(str(values["email"]), exclude_id=current.id)

        updated = replace(current, **values)
        try:
            result = self.repository.update(updated, group_id)
        except sqlite3.IntegrityError as error:
            raise self._translate_integrity_error(error) from error
        if result is None:
            raise StudentNotFoundError(
                f"Студент с ID {current.id} не найден",
                code="STUDENT_NOT_FOUND",
            )
        return result

    def patch_student(self, student_id: int | str, data: Mapping[str, Any]) -> Student:
        current = self.get_student(student_id)
        values = self._validate_student_data(data, partial=True)

        if "group" in values:
            group_id = self._require_group(str(values["group"]))
        else:
            group_id = self._require_group(current.group)

        if "email" in values:
            self._ensure_email_is_free(str(values["email"]), exclude_id=current.id)

        updated = replace(current, **values)
        try:
            result = self.repository.update(updated, group_id)
        except sqlite3.IntegrityError as error:
            raise self._translate_integrity_error(error) from error
        if result is None:
            raise StudentNotFoundError(
                f"Студент с ID {current.id} не найден",
                code="STUDENT_NOT_FOUND",
            )
        return result

    def delete_student(self, student_id: int | str) -> None:
        parsed_id = self._parse_id(student_id)
        if not self.repository.delete(parsed_id):
            raise StudentNotFoundError(
                f"Студент с ID {parsed_id} не найден",
                code="STUDENT_NOT_FOUND",
            )

    def enroll_student(
        self,
        student_id: int | str,
        data: Mapping[str, Any],
    ) -> list[Enrollment]:
        """Выставить несколько оценок одной транзакцией."""
        student = self.get_student(student_id)

        if not isinstance(data, Mapping):
            raise ValidationError(
                "Тело запроса должно быть JSON-объектом",
                code="INVALID_JSON",
            )
        unknown_fields = set(data) - {"subjects"}
        if unknown_fields:
            raise ValidationError(
                "Неизвестные поля: " + ", ".join(sorted(unknown_fields)),
                code="UNKNOWN_FIELD",
            )
        subjects = data.get("subjects")
        if not isinstance(subjects, list) or not subjects:
            raise ValidationError(
                "Поле subjects должно быть непустым массивом",
                code="INVALID_SUBJECTS",
            )

        items: list[tuple[int, int]] = []
        seen_subjects: set[int] = set()
        for index, item in enumerate(subjects, start=1):
            if not isinstance(item, Mapping):
                raise ValidationError(
                    f"Элемент subjects[{index}] должен быть объектом",
                    code="INVALID_SUBJECT_ITEM",
                )
            unknown = set(item) - {"subject_id", "grade"}
            if unknown:
                raise ValidationError(
                    f"Элемент subjects[{index}] содержит неизвестные поля: "
                    + ", ".join(sorted(unknown)),
                    code="UNKNOWN_FIELD",
                )
            if "subject_id" not in item or "grade" not in item:
                raise ValidationError(
                    f"Элемент subjects[{index}] должен содержать subject_id и grade",
                    code="MISSING_FIELD",
                )

            subject_id = self._parse_positive_int(
                item["subject_id"], "subject_id", "INVALID_SUBJECT_ID"
            )
            grade = self._parse_grade_value(item["grade"])

            if subject_id in seen_subjects:
                raise ValidationError(
                    f"Предмет {subject_id} указан несколько раз",
                    code="DUPLICATE_SUBJECT",
                )
            seen_subjects.add(subject_id)
            items.append((subject_id, grade))

        existing = self.repository.get_subject_ids(list(seen_subjects))
        missing = sorted(seen_subjects - existing)
        if missing:
            raise SubjectNotFoundError(
                "Предметы не найдены: " + ", ".join(str(item) for item in missing),
                code="SUBJECT_NOT_FOUND",
            )

        # Все вставки выполняются в одной транзакции в Repository.
        self.repository.upsert_enrollments(student.id, items)
        return self.repository.get_enrollments(student.id)

    def remove_subject(self, student_id: int | str, subject_id: int | str) -> None:
        student = self.get_student(student_id)
        parsed_subject_id = self._parse_positive_int(
            subject_id, "subject_id", "INVALID_SUBJECT_ID"
        )
        if not self.repository.delete_enrollment(student.id, parsed_subject_id):
            raise EnrollmentNotFoundError(
                f"У студента {student.id} нет оценки по предмету {parsed_subject_id}",
                code="ENROLLMENT_NOT_FOUND",
            )

    # ------------------------------------------------------------------
    # Валидация
    # ------------------------------------------------------------------
    def _validate_student_data(
        self,
        data: Mapping[str, Any],
        *,
        partial: bool,
    ) -> dict[str, Any]:
        if not isinstance(data, Mapping):
            raise ValidationError(
                "Тело запроса должно быть JSON-объектом",
                code="INVALID_JSON",
            )

        unknown_fields = set(data) - set(STUDENT_FIELDS)
        if unknown_fields:
            raise ValidationError(
                "Неизвестные поля: " + ", ".join(sorted(unknown_fields)),
                code="UNKNOWN_FIELD",
            )

        if partial and not data:
            raise ValidationError(
                "Для частичного изменения нужно передать хотя бы одно поле",
                code="EMPTY_PATCH",
            )

        if not partial:
            missing_fields = [field for field in STUDENT_FIELDS if field not in data]
            if missing_fields:
                raise ValidationError(
                    "Отсутствуют обязательные поля: " + ", ".join(missing_fields),
                    code="MISSING_FIELD",
                )

        values: dict[str, Any] = {}
        if "full_name" in data:
            values["full_name"] = self._normalize_text(
                data["full_name"], "full_name", max_length=120
            )
        if "group" in data:
            values["group"] = self._normalize_text(
                data["group"], "group", max_length=30
            )
        if "course" in data:
            values["course"] = self._parse_course(data["course"])
        if "email" in data:
            email = self._normalize_text(data["email"], "email", max_length=120).lower()
            if not EMAIL_PATTERN.fullmatch(email):
                raise ValidationError(
                    "Поле email должно содержать корректный адрес электронной почты",
                    code="INVALID_EMAIL",
                )
            values["email"] = email
        return values

    def _require_group(self, group_name: str) -> int:
        group_id = self.repository.get_group_id(group_name)
        if group_id is None:
            raise GroupNotFoundError(
                f"Группа {group_name} не найдена",
                code="GROUP_NOT_FOUND",
            )
        return group_id

    def _ensure_email_is_free(self, email: str, exclude_id: int | None = None) -> None:
        if self.repository.email_exists(email, exclude_id=exclude_id):
            raise DuplicateEmailError(
                f"Email {email} уже используется другим студентом",
                code="DUPLICATE_EMAIL",
            )

    @staticmethod
    def _translate_integrity_error(error: sqlite3.IntegrityError) -> Exception:
        message = str(error).lower()
        if "students.email" in message or "unique" in message:
            return DuplicateEmailError(
                "Email уже используется другим студентом",
                code="DUPLICATE_EMAIL",
            )
        return ValidationError(
            "Нарушено ограничение целостности базы данных",
            code="INTEGRITY_ERROR",
        )

    @staticmethod
    def _normalize_text(value: Any, field: str, *, max_length: int) -> str:
        if not isinstance(value, str):
            raise ValidationError(
                f"Поле {field} должно быть строкой",
                code="INVALID_FIELD_TYPE",
            )
        normalized = value.strip()
        if not normalized:
            raise ValidationError(
                f"Поле {field} не может быть пустым",
                code="EMPTY_FIELD",
            )
        if len(normalized) > max_length:
            raise ValidationError(
                f"Поле {field} не должно быть длиннее {max_length} символов",
                code="FIELD_TOO_LONG",
            )
        return normalized

    @staticmethod
    def _parse_id(value: int | str) -> int:
        return StudentService._parse_positive_int(value, "ID", "INVALID_ID")

    @staticmethod
    def _parse_positive_int(value: Any, field: str, code: str) -> int:
        if isinstance(value, bool) or isinstance(value, float) and not value.is_integer():
            raise ValidationError(
                f"Поле {field} должно быть целым положительным числом",
                code=code,
            )
        try:
            number = int(value)
        except (TypeError, ValueError) as error:
            raise ValidationError(
                f"Поле {field} должно быть целым положительным числом",
                code=code,
            ) from error
        if number <= 0:
            raise ValidationError(
                f"Поле {field} должно быть целым положительным числом",
                code=code,
            )
        return number

    @staticmethod
    def _parse_course(value: int | str) -> int:
        if isinstance(value, bool) or isinstance(value, float) and not value.is_integer():
            raise ValidationError(
                "Курс должен быть целым числом от 1 до 6",
                code="INVALID_COURSE",
            )
        try:
            course = int(value)
        except (TypeError, ValueError) as error:
            raise ValidationError(
                "Курс должен быть целым числом от 1 до 6",
                code="INVALID_COURSE",
            ) from error
        if not 1 <= course <= MAX_COURSE:
            raise ValidationError(
                "Курс должен быть целым числом от 1 до 6",
                code="INVALID_COURSE",
            )
        return course

    @staticmethod
    def _parse_grade(value: float | int | str, field: str) -> float:
        if isinstance(value, bool):
            raise ValidationError(
                f"Поле {field} должно быть числом от 0 до 5",
                code="INVALID_GRADE",
            )
        try:
            grade = float(value)
        except (TypeError, ValueError) as error:
            raise ValidationError(
                f"Поле {field} должно быть числом от 0 до 5",
                code="INVALID_GRADE",
            ) from error
        if not 0 <= grade <= MAX_GRADE:
            raise ValidationError(
                f"Поле {field} должно быть числом от 0 до 5",
                code="INVALID_GRADE",
            )
        return grade

    @staticmethod
    def _parse_grade_value(value: Any) -> int:
        if isinstance(value, bool) or isinstance(value, float) and not value.is_integer():
            raise ValidationError(
                "Оценка должна быть целым числом от 2 до 5",
                code="INVALID_GRADE",
            )
        try:
            grade = int(value)
        except (TypeError, ValueError) as error:
            raise ValidationError(
                "Оценка должна быть целым числом от 2 до 5",
                code="INVALID_GRADE",
            ) from error
        if not 2 <= grade <= 5:
            raise ValidationError(
                "Оценка должна быть целым числом от 2 до 5",
                code="INVALID_GRADE",
            )
        return grade
