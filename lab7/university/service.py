import re
from dataclasses import replace

from .exceptions import NotFoundError, ValidationError
from .interfaces import Notifier, Repository
from .models import Course, Grade, Student, Teacher

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class UniversityService:
    """Бизнес-логика университета.

    Все зависимости переданы через конструктор (Dependency Injection, DIP).
    Сервис ничего не знает о консоли, файлах и конкретных каналах уведомлений.
    """

    def __init__(
        self,
        students: Repository[Student],
        teachers: Repository[Teacher],
        courses: Repository[Course],
        grades: Repository[Grade],
        notifier: Notifier,
    ) -> None:
        self.students = students
        self.teachers = teachers
        self.courses = courses
        self.grades = grades
        self.notifier = notifier

    # ------------------------------------------------------------------
    # Создание и чтение
    # ------------------------------------------------------------------
    def add_student(self, full_name: str, email: str, group: str) -> Student:
        full_name = self._required_text(full_name, "ФИО")
        group = self._required_text(group, "Группа")
        email = self._valid_email(email)
        self._ensure_email_is_free(email)
        return self.students.add(
            Student(id=0, full_name=full_name, email=email, group=group)
        )

    def add_teacher(
        self,
        full_name: str,
        email: str,
        department: str,
        position: str,
    ) -> Teacher:
        full_name = self._required_text(full_name, "ФИО")
        department = self._required_text(department, "Кафедра")
        position = self._required_text(position, "Должность")
        email = self._valid_email(email)
        self._ensure_email_is_free(email)
        return self.teachers.add(
            Teacher(
                id=0,
                full_name=full_name,
                email=email,
                department=department,
                position=position,
            )
        )

    def create_course(
        self,
        title: str,
        credits: int,
        teacher_id: int | None = None,
    ) -> Course:
        title = self._required_text(title, "Название курса")
        if isinstance(credits, bool) or not isinstance(credits, int) or not 1 <= credits <= 20:
            raise ValidationError("Количество кредитов должно быть целым числом от 1 до 20")
        if teacher_id is not None:
            self._get_teacher(teacher_id)
        return self.courses.add(
            Course(id=0, title=title, credits=credits, teacher_id=teacher_id)
        )

    def get_student(self, student_id: int) -> Student:
        student = self.students.get(student_id)
        if student is None:
            raise NotFoundError(f"Студент с ID {student_id} не найден")
        return student

    def get_teacher(self, teacher_id: int) -> Teacher:
        return self._get_teacher(teacher_id)

    def get_course(self, course_id: int) -> Course:
        course = self.courses.get(course_id)
        if course is None:
            raise NotFoundError(f"Курс с ID {course_id} не найден")
        return course

    def list_students(self) -> list[Student]:
        return self.students.get_all()

    def list_teachers(self) -> list[Teacher]:
        return self.teachers.get_all()

    def list_courses(self) -> list[Course]:
        return self.courses.get_all()

    def list_grades(self) -> list[Grade]:
        return self.grades.get_all()

    # ------------------------------------------------------------------
    # Бизнес-операции варианта
    # ------------------------------------------------------------------
    def assign_teacher(self, course_id: int, teacher_id: int) -> Course:
        course = self.get_course(course_id)
        teacher = self._get_teacher(teacher_id)
        updated = replace(course, teacher_id=teacher.id)
        self.courses.update(updated)
        self.notifier.send(
            teacher.email,
            "Назначение преподавателем",
            f"Вы назначены преподавателем курса «{course.title}»",
        )
        return updated

    def enroll_student(self, student_id: int, course_id: int) -> Student:
        student = self.get_student(student_id)
        course = self.get_course(course_id)
        if course.id in student.enrolled_course_ids:
            raise ValidationError(
                f"Студент уже зачислен на курс «{course.title}»"
            )

        updated = replace(
            student,
            enrolled_course_ids=[*student.enrolled_course_ids, course.id],
        )
        self.students.update(updated)
        self.notifier.send(
            student.email,
            "Зачисление на курс",
            f"Вы зачислены на курс «{course.title}»",
        )
        return updated

    def assign_grade(
        self,
        student_id: int,
        course_id: int,
        value: int,
        comment: str = "",
    ) -> Grade:
        student = self.get_student(student_id)
        course = self.get_course(course_id)
        if isinstance(value, bool) or not isinstance(value, int) or not 2 <= value <= 5:
            raise ValidationError("Оценка должна быть целым числом от 2 до 5")
        if course.id not in student.enrolled_course_ids:
            raise ValidationError(
                f"Студент не зачислен на курс «{course.title}»"
            )

        grade = self.grades.add(
            Grade(
                id=0,
                student_id=student.id,
                course_id=course.id,
                value=value,
                comment=comment.strip(),
            )
        )
        text = f"Курс «{course.title}»: оценка {value}"
        if grade.comment:
            text += f" ({grade.comment})"
        self.notifier.send(student.email, "Выставлена оценка", text)
        return grade

    # ------------------------------------------------------------------
    # Вспомогательные методы
    # ------------------------------------------------------------------
    def _get_teacher(self, teacher_id: int) -> Teacher:
        teacher = self.teachers.get(teacher_id)
        if teacher is None:
            raise NotFoundError(f"Преподаватель с ID {teacher_id} не найден")
        return teacher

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
