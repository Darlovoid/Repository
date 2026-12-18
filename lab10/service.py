import re
from dataclasses import replace
from typing import Any, Mapping

from exceptions import DuplicateEmailError, StudentNotFoundError, ValidationError
from models import Student
from repository import StudentRepository

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SORT_FIELDS = {"full_name", "group", "course", "average_grade", "email"}
STUDENT_FIELDS = ("full_name", "group", "course", "average_grade", "email")
MAX_COURSE = 6
MAX_GRADE = 5.0
EXCELLENT_GRADE = 4.5


class StudentService:
    """Бизнес-логика работы со студентами.

    HTTP-слой не содержит бизнес-правил: он только принимает запрос,
    вызывает методы сервиса и превращает результат в JSON.
    """

    def __init__(self, repository: StudentRepository) -> None:
        self.repository = repository

    # ------------------------------------------------------------------
    # Чтение
    # ------------------------------------------------------------------
    def get_student(self, student_id: int | str) -> Student:
        """Получить студента по ID или выбросить StudentNotFoundError."""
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
        """Вернуть студентов с фильтрацией и сортировкой.

        Фильтры:
        - group — точное совпадение названия группы без учёта регистра;
        - course — номер курса;
        - min_grade / max_grade — диапазон среднего балла.
        """
        course_value = self._parse_course(course) if course is not None else None
        min_value = (
            self._parse_grade(min_grade, "min_grade") if min_grade is not None else None
        )
        max_value = (
            self._parse_grade(max_grade, "max_grade") if max_grade is not None else None
        )

        if min_value is not None and max_value is not None and min_value > max_value:
            raise ValidationError(
                "min_grade не может быть больше max_grade",
                code="INVALID_GRADE_RANGE",
            )

        group_value = None
        if group is not None:
            group_value = self._normalize_text(group, "group", max_length=30).casefold()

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

        students = self.repository.get_all()

        if group_value is not None:
            students = [s for s in students if s.group.casefold() == group_value]
        if course_value is not None:
            students = [s for s in students if s.course == course_value]
        if min_value is not None:
            students = [s for s in students if s.average_grade >= min_value]
        if max_value is not None:
            students = [s for s in students if s.average_grade <= max_value]

        if sort_field is not None:
            def sort_key(student: Student) -> str | float:
                value = getattr(student, sort_field)
                return value.casefold() if isinstance(value, str) else value

            students.sort(key=sort_key, reverse=sort_order == "desc")

        return students

    def get_statistics(self) -> dict[str, Any]:
        """Специализированная операция варианта: статистика успеваемости."""
        students = self.repository.get_all()
        if not students:
            return {
                "students_count": 0,
                "average_grade": 0.0,
                "min_grade": None,
                "max_grade": None,
                "excellent_students": 0,
                "groups_count": 0,
            }

        grades = [student.average_grade for student in students]
        return {
            "students_count": len(students),
            "average_grade": round(sum(grades) / len(grades), 2),
            "min_grade": min(grades),
            "max_grade": max(grades),
            "excellent_students": sum(
                1 for grade in grades if grade >= EXCELLENT_GRADE
            ),
            "groups_count": len({student.group.casefold() for student in students}),
        }

    # ------------------------------------------------------------------
    # Изменение
    # ------------------------------------------------------------------
    def create_student(self, data: Mapping[str, Any]) -> Student:
        """Создать студента после проверки всех полей."""
        values = self._validate_student_data(data, partial=False)
        self._ensure_email_is_free(str(values["email"]))

        student = Student(id=0, **values)
        return self.repository.create(student)

    def update_student(self, student_id: int | str, data: Mapping[str, Any]) -> Student:
        """Полностью изменить студента (PUT)."""
        current = self.get_student(student_id)
        values = self._validate_student_data(data, partial=False)
        self._ensure_email_is_free(str(values["email"]), exclude_id=current.id)

        updated = replace(current, **values)
        result = self.repository.update(updated)
        if result is None:
            raise StudentNotFoundError(
                f"Студент с ID {current.id} не найден",
                code="STUDENT_NOT_FOUND",
            )
        return result

    def patch_student(self, student_id: int | str, data: Mapping[str, Any]) -> Student:
        """Частично изменить студента (PATCH)."""
        current = self.get_student(student_id)
        values = self._validate_student_data(data, partial=True)
        if "email" in values:
            self._ensure_email_is_free(str(values["email"]), exclude_id=current.id)

        updated = replace(current, **values)
        result = self.repository.update(updated)
        if result is None:
            raise StudentNotFoundError(
                f"Студент с ID {current.id} не найден",
                code="STUDENT_NOT_FOUND",
            )
        return result

    def delete_student(self, student_id: int | str) -> None:
        """Удалить студента или выбросить StudentNotFoundError."""
        parsed_id = self._parse_id(student_id)
        if not self.repository.delete(parsed_id):
            raise StudentNotFoundError(
                f"Студент с ID {parsed_id} не найден",
                code="STUDENT_NOT_FOUND",
            )

    # ------------------------------------------------------------------
    # Валидация
    # ------------------------------------------------------------------
    def _validate_student_data(
        self, data: Mapping[str, Any], *, partial: bool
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
        if "average_grade" in data:
            values["average_grade"] = self._parse_grade(
                data["average_grade"], "average_grade"
            )
        if "email" in data:
            email = self._normalize_text(data["email"], "email", max_length=120).lower()
            if not EMAIL_PATTERN.fullmatch(email):
                raise ValidationError(
                    "Поле email должно содержать корректный адрес электронной почты",
                    code="INVALID_EMAIL",
                )
            values["email"] = email

        return values

    def _ensure_email_is_free(self, email: str, exclude_id: int | None = None) -> None:
        if self.repository.email_exists(email, exclude_id=exclude_id):
            raise DuplicateEmailError(
                f"Email {email} уже используется другим студентом",
                code="DUPLICATE_EMAIL",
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
        if isinstance(value, bool):
            raise ValidationError(
                "ID должен быть целым положительным числом",
                code="INVALID_ID",
            )
        try:
            student_id = int(value)
        except (TypeError, ValueError) as error:
            raise ValidationError(
                "ID должен быть целым положительным числом",
                code="INVALID_ID",
            ) from error

        if student_id <= 0:
            raise ValidationError(
                "ID должен быть целым положительным числом",
                code="INVALID_ID",
            )
        return student_id

    @staticmethod
    def _parse_course(value: int | str) -> int:
        if isinstance(value, bool):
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
