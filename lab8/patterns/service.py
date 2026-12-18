import re
from dataclasses import replace
from datetime import datetime

from .exceptions import NotFoundError, ValidationError
from .factory import UserFactory
from .models import (
    Course,
    EventType,
    Grade,
    GradeEvent,
    Student,
    Teacher,
    UserRole,
)
from .observers import GradeSubject, Observer
from .repository import Repository
from .strategies import GradingStrategy

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class UniversityService:
    """Бизнес-логика университета.

    Зависимости (репозитории, фабрика, стратегия, источник событий)
    передаются через конструктор.
    """

    def __init__(
        self,
        students: Repository[Student],
        teachers: Repository[Teacher],
        courses: Repository[Course],
        grades: Repository[Grade],
        factory: UserFactory,
        strategy: GradingStrategy,
        subject: GradeSubject,
    ) -> None:
        self.students = students
        self.teachers = teachers
        self.courses = courses
        self.grades = grades
        self.factory = factory
        self.strategy = strategy
        self.subject = subject

    # ------------------------------------------------------------------
    # Создание сущностей (через Factory)
    # ------------------------------------------------------------------
    def register_student(self, full_name: str, email: str, group: str) -> Student:
        full_name = self._required_text(full_name, "ФИО")
        group = self._required_text(group, "Группа")
        email = self._valid_email(email)
        self._ensure_email_is_free(email)
        user = self.factory.create(
            UserRole.STUDENT,
            full_name,
            email,
            group=group,
        )
        if not isinstance(user, Student):  # pragma: no cover
            raise ValidationError("Фабрика вернула не студента")
        return self.students.add(user)

    def register_teacher(
        self,
        full_name: str,
        email: str,
        department: str,
        position: str = "Преподаватель",
    ) -> Teacher:
        full_name = self._required_text(full_name, "ФИО")
        department = self._required_text(department, "Кафедра")
        email = self._valid_email(email)
        self._ensure_email_is_free(email)
        user = self.factory.create(
            UserRole.TEACHER,
            full_name,
            email,
            department=department,
            position=position,
        )
        if not isinstance(user, Teacher):  # pragma: no cover
            raise ValidationError("Фабрика вернула не преподавателя")
        return self.teachers.add(user)

    def create_course(
        self,
        title: str,
        credits: int,
        teacher_id: int | None = None,
    ) -> Course:
        title = self._required_text(title, "Название курса")
        if (
            isinstance(credits, bool)
            or not isinstance(credits, int)
            or not 1 <= credits <= 20
        ):
            raise ValidationError(
                "Количество кредитов должно быть целым числом от 1 до 20"
            )
        if teacher_id is not None:
            self.get_teacher(teacher_id)
        return self.courses.add(
            Course(id=0, title=title, credits=credits, teacher_id=teacher_id)
        )

    def assign_teacher(self, course_id: int, teacher_id: int) -> Course:
        course = self.get_course(course_id)
        teacher = self.get_teacher(teacher_id)
        updated = replace(course, teacher_id=teacher.id)
        return self.courses.update(updated)

    def enroll_student(self, student_id: int, course_id: int) -> Student:
        student = self.get_student(student_id)
        course = self.get_course(course_id)
        if course.id in student.course_ids:
            raise ValidationError(f"Студент уже зачислен на курс «{course.title}»")
        updated = replace(student, course_ids=[*student.course_ids, course.id])
        return self.students.update(updated)

    # ------------------------------------------------------------------
    # Оценивание (Strategy + Observer)
    # ------------------------------------------------------------------
    def assign_grade(self, student_id: int, course_id: int, value: int) -> Grade:
        student = self.get_student(student_id)
        course = self.get_course(course_id)
        if course.id not in student.course_ids:
            raise ValidationError(f"Студент не зачислен на курс «{course.title}»")

        result = self.strategy.evaluate(value)
        grade = self.grades.add(
            Grade(
                id=0,
                student_id=student.id,
                course_id=course.id,
                value=value,
                mode=result.mode,
                result_text=result.text,
                passed=result.passed,
                score=result.score,
                graded_at=datetime.now().isoformat(timespec="seconds"),
            )
        )
        self.subject.notify(
            GradeEvent(
                event_type=EventType.GRADE_ASSIGNED,
                student=student,
                course=course,
                grade=grade,
                result=result,
            )
        )
        return grade

    def update_grade(self, grade_id: int, new_value: int) -> Grade:
        grade = self.grades.get(grade_id)
        if grade is None:
            raise NotFoundError(f"Оценка с ID {grade_id} не найдена")
        student = self.get_student(grade.student_id)
        course = self.get_course(grade.course_id)

        result = self.strategy.evaluate(new_value)
        updated = replace(
            grade,
            value=new_value,
            mode=result.mode,
            result_text=result.text,
            passed=result.passed,
            score=result.score,
            graded_at=datetime.now().isoformat(timespec="seconds"),
        )
        self.grades.update(updated)
        self.subject.notify(
            GradeEvent(
                event_type=EventType.GRADE_UPDATED,
                student=student,
                course=course,
                grade=updated,
                result=result,
            )
        )
        return updated

    def set_strategy(self, strategy: GradingStrategy) -> None:
        """Переключить стратегию без изменения сервиса."""
        self.strategy = strategy

    def attach_observer(self, observer: Observer) -> None:
        self.subject.attach(observer)

    def detach_observer(self, observer: Observer) -> None:
        self.subject.detach(observer)

    # ------------------------------------------------------------------
    # Чтение
    # ------------------------------------------------------------------
    def get_student(self, student_id: int) -> Student:
        student = self.students.get(student_id)
        if student is None:
            raise NotFoundError(f"Студент с ID {student_id} не найден")
        return student

    def get_teacher(self, teacher_id: int) -> Teacher:
        teacher = self.teachers.get(teacher_id)
        if teacher is None:
            raise NotFoundError(f"Преподаватель с ID {teacher_id} не найден")
        return teacher

    def get_course(self, course_id: int) -> Course:
        course = self.courses.get(course_id)
        if course is None:
            raise NotFoundError(f"Курс с ID {course_id} не найден")
        return course

    def get_grade(self, grade_id: int) -> Grade:
        grade = self.grades.get(grade_id)
        if grade is None:
            raise NotFoundError(f"Оценка с ID {grade_id} не найдена")
        return grade

    def list_students(self) -> list[Student]:
        return self.students.get_all()

    def list_teachers(self) -> list[Teacher]:
        return self.teachers.get_all()

    def list_courses(self) -> list[Course]:
        return self.courses.get_all()

    def list_grades(self) -> list[Grade]:
        return self.grades.get_all()

    def get_student_grades(self, student_id: int) -> list[Grade]:
        self.get_student(student_id)
        return [grade for grade in self.grades.get_all() if grade.student_id == student_id]

    # ------------------------------------------------------------------
    # Валидация
    # ------------------------------------------------------------------
    def _ensure_email_is_free(self, email: str) -> None:
        normalized = email.casefold()
        everyone = [*self.students.get_all(), *self.teachers.get_all()]
        if any(person.email.casefold() == normalized for person in everyone):
            raise ValidationError(f"Email {email} уже используется")

    @staticmethod
    def _required_text(value: str, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"Поле «{field}» не может быть пустым")
        return value.strip()

    @staticmethod
    def _valid_email(value: str) -> str:
        if not isinstance(value, str) or not EMAIL_PATTERN.fullmatch(value.strip()):
            raise ValidationError("Некорректный формат email")
        return value.strip().lower()
