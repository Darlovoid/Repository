"""Первоначальная наивная реализация ЛР №8 без паттернов проектирования.

Проблемы:
- создание Student/Teacher выполняется через if/elif (нет Factory);
- режим оценивания выбирается через if/elif (нет Strategy);
- данные хранятся в списках прямо в классе (нет Repository);
- уведомление студента, журналирование и статистика жёстко встроены
  в метод assign_grade (нет Observer);
- бизнес-логика, хранение, уведомления и консольный интерфейс смешаны.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Student:
    id: int
    full_name: str
    group: str
    email: str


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


class NaiveUniversitySystem:
    def __init__(self) -> None:
        self.students: list[Student] = []
        self.teachers: list[Teacher] = []
        self.courses: list[Course] = []
        self.grades: list[dict] = []
        self.notification_log: list[str] = []
        self.change_log: list[str] = []
        self.total_grades = 0
        self.passed_count = 0

    # if/elif вместо Factory
    def add_user(self, role: str, full_name: str, **kwargs):
        if role == "student":
            student = Student(
                id=len(self.students) + 1,
                full_name=full_name,
                group=kwargs.get("group", ""),
                email=kwargs.get("email", ""),
            )
            self.students.append(student)
            return student
        elif role == "teacher":
            teacher = Teacher(
                id=len(self.teachers) + 1,
                full_name=full_name,
                department=kwargs.get("department", ""),
            )
            self.teachers.append(teacher)
            return teacher
        else:
            raise ValueError("Неизвестная роль")

    def create_course(self, title: str, credits: int):
        course = Course(len(self.courses) + 1, title, credits)
        self.courses.append(course)
        return course

    def enroll_student(self, student_id: int, course_id: int):
        student = next(
            (item for item in self.students if item.id == student_id), None
        )
        course = next((item for item in self.courses if item.id == course_id), None)
        if student is None or course is None:
            raise ValueError("Студент или курс не найден")
        if not hasattr(student, "course_ids"):
            setattr(student, "course_ids", [])
        if course_id in getattr(student, "course_ids"):
            raise ValueError("Студент уже зачислен")
        getattr(student, "course_ids").append(course_id)

    # if/elif вместо Strategy; уведомление, лог и статистика прямо здесь
    def assign_grade(self, student_id: int, course_id: int, value: int, mode: str):
        student = next(
            (item for item in self.students if item.id == student_id), None
        )
        course = next((item for item in self.courses if item.id == course_id), None)
        if student is None or course is None:
            raise ValueError("Студент или курс не найден")
        if course_id not in getattr(student, "course_ids", []):
            raise ValueError("Студент не зачислен на курс")
        if not 2 <= value <= 5:
            raise ValueError("Оценка должна быть от 2 до 5")

        if mode == "standard":
            labels = {5: "отлично", 4: "хорошо", 3: "удовл.", 2: "неудовл."}
            result = labels[value]
            passed = value >= 3
        elif mode == "rating":
            score = value * 20
            result = f"{score}/100"
            passed = score >= 60
        elif mode == "pass_fail":
            result = "зачтено" if value >= 3 else "не зачтено"
            passed = value >= 3
        else:
            raise ValueError("Неизвестный режим оценивания")

        grade = {
            "id": len(self.grades) + 1,
            "student_id": student_id,
            "course_id": course_id,
            "value": value,
            "mode": mode,
            "result": result,
        }
        self.grades.append(grade)

        # Observer отсутствует: всё делается вручную в одном методе.
        message = f"Студент {student.full_name}: {course.title} — {result}"
        print(f"[УВЕДОМЛЕНИЕ -> {student.email}] {message}")
        self.notification_log.append(message)
        self.change_log.append(
            f"{datetime.now().isoformat(timespec='seconds')} {message}"
        )
        self.total_grades += 1
        self.passed_count += int(passed)
        return result

    def print_statistics(self) -> None:
        average = (
            sum(grade["value"] for grade in self.grades) / self.total_grades
            if self.total_grades
            else 0.0
        )
        print(
            f"Всего оценок: {self.total_grades}, зачтено: {self.passed_count}, "
            f"средний балл: {average:.2f}"
        )

    def run(self) -> None:
        while True:
            print(
                "\n=== НАИВНАЯ ВЕРСИЯ (ЛР №8) ===\n"
                "1. Показать студентов\n"
                "2. Выставить оценку\n"
                "3. Статистика\n"
                "4. Журнал\n"
                "0. Выход"
            )
            choice = input("Выберите действие: ").strip()
            try:
                if choice == "1":
                    for student in self.students:
                        print(student)
                elif choice == "2":
                    sid = int(input("ID студента: "))
                    cid = int(input("ID курса: "))
                    value = int(input("Оценка (2-5): "))
                    mode = input("Режим (standard/rating/pass_fail): ").strip()
                    print("Результат:", self.assign_grade(sid, cid, value, mode))
                elif choice == "3":
                    self.print_statistics()
                elif choice == "4":
                    for record in self.change_log:
                        print(record)
                elif choice == "0":
                    break
                else:
                    print("Неверный пункт")
            except ValueError as error:
                print(f"Ошибка: {error}")


def main() -> None:
    system = NaiveUniversitySystem()
    teacher = system.add_user(
        "teacher",
        "Орлов Виктор Павлович",
        department="Информационные технологии",
    )
    student = system.add_user(
        "student",
        "Иванов Алексей Сергеевич",
        group="ИВТ-21",
        email="a.ivanov@university.ru",
    )
    course = system.create_course("Программирование", 5)
    course.teacher_id = teacher.id
    system.enroll_student(student.id, course.id)
    system.assign_grade(student.id, course.id, 5, "standard")
    system.run()


if __name__ == "__main__":
    main()
