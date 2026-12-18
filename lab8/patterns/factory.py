from typing import Any

from .exceptions import ValidationError
from .models import Student, Teacher, UserRole


class UserFactory:
    """Фабрика пользователей: создаёт Student или Teacher по роли."""

    @staticmethod
    def create(
        role: UserRole | str,
        full_name: str,
        email: str,
        **details: Any,
    ) -> Student | Teacher:
        try:
            user_role = role if isinstance(role, UserRole) else UserRole(role)
        except ValueError as error:
            raise ValidationError(f"Неизвестная роль пользователя: {role}") from error

        if not isinstance(full_name, str) or not full_name.strip():
            raise ValidationError("ФИО не может быть пустым")
        if not isinstance(email, str) or not email.strip():
            raise ValidationError("Email не может быть пустым")

        if user_role is UserRole.STUDENT:
            group = str(details.get("group", "")).strip()
            if not group:
                raise ValidationError("Для студента необходимо указать группу")
            return Student(
                id=0,
                full_name=full_name.strip(),
                email=email.strip().lower(),
                group=group,
            )

        if user_role is UserRole.TEACHER:
            department = str(details.get("department", "")).strip()
            if not department:
                raise ValidationError("Для преподавателя необходимо указать кафедру")
            position = str(details.get("position", "Преподаватель")).strip()
            return Teacher(
                id=0,
                full_name=full_name.strip(),
                email=email.strip().lower(),
                department=department,
                position=position or "Преподаватель",
            )

        raise ValidationError(f"Неподдерживаемая роль: {user_role}")  # pragma: no cover
