"""Первоначальная проблемная версия приложения «Университет» (этап 1 ЛР №7).

Файл намеренно содержит нарушения SOLID:
- SRP: UniversitySystem хранит данные, реализует бизнес-логику, уведомления,
  отчёты и консольный интерфейс;
- OCP: роли, режимы оценивания и каналы уведомлений выбираются через if/elif;
- LSP: GuestStudent наследуется от Student, но не может быть зачислен;
- ISP: интерфейс UniversityOperations объединяет методы хранения, бизнес-логики,
  отчётности и консольного меню;
- DIP: UniversitySystem сам создаёт ConsoleNotification и зависит от списков.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass
class Student:
    id: int
    full_name: str
    group: str
    email: str = ""
    courses: list[int] | None = None

    def __post_init__(self) -> None:
        if self.courses is None:
            self.courses = []

    def enroll(self, course_id: int) -> None:
        self.courses.append(course_id)


class GuestStudent(Student):
    """Проблемная иерархия: гость не умеет зачисляться, но является Student."""

    def enroll(self, course_id: int) -> None:
        raise NotImplementedError("Гость не может быть зачислен на курс")


@dataclass
class Teacher:
    id: int
    full_name: str
    department: str


@dataclass
class Course:
    id: int
    title: str
    credits: int
    teacher_id: int | None = None


class ConsoleNotification:
    """Конкретный канал уведомлений, жёстко создаваемый внутри системы."""

    def send(self, recipient: str, message: str) -> None:
        print(f"[УВЕДОМЛЕНИЕ -> {recipient}] {message}")


class UniversityOperations(ABC):
    """Чрезмерно большой интерфейс (нарушение ISP)."""

    @abstractmethod
    def add_user(self, role: str, full_name: str, **kwargs): ...

    @abstractmethod
    def create_course(self, title: str, credits: int): ...

    @abstractmethod
    def enroll_student(self, student_id: int, course_id: int): ...

    @abstractmethod
    def assign_teacher(self, course_id: int, teacher_id: int): ...

    @abstractmethod
    def assign_grade(self, student_id: int, course_id: int, value: int, mode: str): ...

    @abstractmethod
    def send_notification(self, channel: str, recipient: str, message: str): ...

    @abstractmethod
    def generate_report(self) -> str: ...

    @abstractmethod
    def save_data(self) -> None: ...

    @abstractmethod
    def load_data(self) -> None: ...

    @abstractmethod
    def show_students(self) -> None: ...

    @abstractmethod
    def run(self) -> None: ...


class UniversitySystem(UniversityOperations):
    """Класс-«бог»: несколько ответственностей в одном месте."""

    def __init__(self) -> None:
        self.students: list[Student] = []
        self.teachers: list[Teacher] = []
        self.courses: list[Course] = []
        self.grades: list[dict] = []
        self.notification = ConsoleNotification()  # нарушение DIP

    # --- создание сущностей: if/elif вместо Factory (OCP) ---
    def add_user(self, role: str, full_name: str, **kwargs):
        if role == "student":
            user = Student(
                id=len(self.students) + 1,
                full_name=full_name,
                group=kwargs.get("group", ""),
                email=kwargs.get("email", ""),
            )
            self.students.append(user)
            return user
        elif role == "teacher":
            user = Teacher(
                id=len(self.teachers) + 1,
                full_name=full_name,
                department=kwargs.get("department", ""),
            )
            self.teachers.append(user)
            return user
        else:
            raise ValueError("Неизвестная роль")

    def create_course(self, title: str, credits: int):
        course = Course(len(self.courses) + 1, title, credits)
        self.courses.append(course)
        return course

    def find_student(self, student_id: int) -> Student | None:
        for student in self.students:
            if student.id == student_id:
                return student
        return None

    def find_course(self, course_id: int) -> Course | None:
        for course in self.courses:
            if course.id == course_id:
                return course
        return None

    # --- бизнес-операции с жёсткими зависимостями ---
    def enroll_student(self, student_id: int, course_id: int):
        student = self.find_student(student_id)
        course = self.find_course(course_id)
        if student is None or course is None:
            raise ValueError("Студент или курс не найден")
        if course_id in student.courses:
            raise ValueError("Студент уже зачислен")
        student.enroll(course_id)
        self.send_notification("console", student.email or student.full_name, "Вы зачислены")
        return student

    def assign_teacher(self, course_id: int, teacher_id: int):
        course = self.find_course(course_id)
        teacher = next((t for t in self.teachers if t.id == teacher_id), None)
        if course is None or teacher is None:
            raise ValueError("Курс или преподаватель не найден")
        course.teacher_id = teacher_id
        self.send_notification("console", teacher.full_name, "Вы назначены преподавателем")
        return course

    # --- if/elif вместо Strategy (OCP) ---
    def assign_grade(self, student_id: int, course_id: int, value: int, mode: str):
        student = self.find_student(student_id)
        course = self.find_course(course_id)
        if student is None or course is None:
            raise ValueError("Студент или курс не найден")
        if course_id not in student.courses:
            raise ValueError("Студент не зачислен на курс")
        if not 2 <= value <= 5:
            raise ValueError("Оценка должна быть от 2 до 5")

        if mode == "standard":
            result = {5: "отлично", 4: "хорошо", 3: "удовл.", 2: "неудовл."}[value]
        elif mode == "rating":
            result = f"{value * 20}/100"
        elif mode == "pass_fail":
            result = "зачтено" if value >= 3 else "не зачтено"
        else:
            raise ValueError("Неизвестный режим оценивания")

        self.grades.append(
            {
                "student_id": student_id,
                "course_id": course_id,
                "value": value,
                "mode": mode,
                "result": result,
            }
        )
        self.send_notification("console", student.full_name, f"Оценка: {result}")
        return result

    # --- if/elif вместо абстракции уведомлений (OCP/DIP) ---
    def send_notification(self, channel: str, recipient: str, message: str):
        if channel == "console":
            self.notification.send(recipient, message)
        elif channel == "email":
            print(f"[EMAIL -> {recipient}] {message}")
        elif channel == "sms":
            print(f"[SMS -> {recipient}] {message}")
        else:
            raise ValueError("Неизвестный канал")

    # --- отчёт и хранение внутри того же класса (SRP) ---
    def generate_report(self) -> str:
        lines = ["ОТЧЁТ ПО УНИВЕРСИТЕТУ", "=" * 24]
        for student in self.students:
            values = [
                grade["value"]
                for grade in self.grades
                if grade["student_id"] == student.id
            ]
            average = sum(values) / len(values) if values else 0.0
            lines.append(
                f"{student.id}. {student.full_name} | группа {student.group} | "
                f"средний балл: {average:.2f}"
            )
        return "\n".join(lines)

    def save_data(self) -> None:
        print(
            f"[{datetime.now():%H:%M:%S}] Сохранено {len(self.students)} студентов "
            "в память (файл не используется)"
        )

    def load_data(self) -> None:
        print("Данные уже находятся в списках памяти")

    # --- консольный интерфейс внутри бизнес-класса (SRP) ---
    def show_students(self) -> None:
        for student in self.students:
            print(f"{student.id}. {student.full_name} ({student.group})")

    def run(self) -> None:
        while True:
            print(
                "\n=== ПРОБЛЕМНАЯ ВЕРСИЯ (ЛР №7) ===\n"
                "1. Показать студентов\n"
                "2. Зачислить студента\n"
                "3. Выставить оценку\n"
                "4. Отчёт\n"
                "0. Выход"
            )
            choice = input("Выберите действие: ").strip()
            try:
                if choice == "1":
                    self.show_students()
                elif choice == "2":
                    sid = int(input("ID студента: "))
                    cid = int(input("ID курса: "))
                    self.enroll_student(sid, cid)
                elif choice == "3":
                    sid = int(input("ID студента: "))
                    cid = int(input("ID курса: "))
                    value = int(input("Оценка: "))
                    mode = input("Режим (standard/rating/pass_fail): ").strip()
                    print("Результат:", self.assign_grade(sid, cid, value, mode))
                elif choice == "4":
                    print(self.generate_report())
                elif choice == "0":
                    break
                else:
                    print("Неверный пункт")
            except (ValueError, NotImplementedError) as error:
                print(f"Ошибка: {error}")


def main() -> None:
    system = UniversitySystem()
    student = system.add_user(
        "student",
        "Иванов Алексей Сергеевич",
        group="ИВТ-21",
        email="a.ivanov@university.ru",
    )
    guest = GuestStudent(
        id=2,
        full_name="Гостевой Пользователь",
        group="Гость",
        email="guest@university.ru",
    )
    system.students.append(guest)
    system.add_user(
        "teacher",
        "Орлов Виктор Павлович",
        department="Информационные технологии",
    )
    course = system.create_course("Программирование", 5)
    system.assign_teacher(course.id, 1)
    system.enroll_student(student.id, course.id)
    system.assign_grade(student.id, course.id, 5, "standard")
    system.run()


if __name__ == "__main__":
    main()
