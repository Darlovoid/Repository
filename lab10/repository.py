import threading
from dataclasses import replace
from typing import Iterable

from models import Student


class StudentRepository:
    """Потокобезопасное хранилище студентов в памяти.

    В лабораторной работе №10 база данных и ORM не используются:
    данные хранятся в обычном словаре, ключом является ID студента.
    """

    def __init__(self, students: Iterable[Student] | None = None) -> None:
        self._students: dict[int, Student] = {}
        for student in students or []:
            self._students[student.id] = student
        self._next_id = max(self._students, default=0) + 1
        self._lock = threading.RLock()

    def get_all(self) -> list[Student]:
        """Вернуть копию списка всех студентов."""
        with self._lock:
            return list(self._students.values())

    def get_by_id(self, student_id: int) -> Student | None:
        """Найти студента по ID или вернуть None."""
        with self._lock:
            return self._students.get(student_id)

    def create(self, student: Student) -> Student:
        """Сохранить нового студента и назначить ему следующий ID."""
        with self._lock:
            created = replace(student, id=self._next_id)
            self._students[created.id] = created
            self._next_id += 1
            return created

    def update(self, student: Student) -> Student | None:
        """Полностью заменить существующего студента."""
        with self._lock:
            if student.id not in self._students:
                return None
            self._students[student.id] = student
            return student

    def delete(self, student_id: int) -> bool:
        """Удалить студента. Вернуть True, если запись существовала."""
        with self._lock:
            if student_id not in self._students:
                return False
            del self._students[student_id]
            return True

    def email_exists(self, email: str, exclude_id: int | None = None) -> bool:
        """Проверить, занят ли email (без учёта регистра)."""
        normalized = email.strip().casefold()
        with self._lock:
            return any(
                student.email.casefold() == normalized and student.id != exclude_id
                for student in self._students.values()
            )
