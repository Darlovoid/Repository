import argparse

from patterns.factory import UserFactory
from patterns.models import Course, Grade, Student, Teacher
from patterns.observers import (
    GradeLoggerObserver,
    GradeSubject,
    StatisticsObserver,
    StudentNotificationObserver,
)
from patterns.repository import InMemoryRepository
from patterns.service import UniversityService
from patterns.strategies import GradingStrategyFactory
from patterns.ui import ConsoleUI


def build_service(mode: str):
    students = InMemoryRepository[Student]()
    teachers = InMemoryRepository[Teacher]()
    courses = InMemoryRepository[Course]()
    grades = InMemoryRepository[Grade]()

    subject = GradeSubject()
    notifications = StudentNotificationObserver(output_fn=print)
    grade_logger = GradeLoggerObserver()
    statistics = StatisticsObserver()
    subject.attach(notifications)
    subject.attach(grade_logger)
    subject.attach(statistics)

    service = UniversityService(
        students=students,
        teachers=teachers,
        courses=courses,
        grades=grades,
        factory=UserFactory(),
        strategy=GradingStrategyFactory.create(mode),
        subject=subject,
    )
    return service, notifications, grade_logger, statistics


def seed_demo(service: UniversityService) -> None:
    if service.list_students():
        return

    teacher_1 = service.register_teacher(
        "Орлов Виктор Павлович",
        "v.orlov@university.ru",
        "Информационные технологии",
        "Профессор",
    )
    teacher_2 = service.register_teacher(
        "Соколов Андрей Петрович",
        "a.sokolov@university.ru",
        "Программная инженерия",
        "Доцент",
    )

    student_1 = service.register_student(
        "Иванов Алексей Сергеевич",
        "a.ivanov@university.ru",
        "ИВТ-21",
    )
    student_2 = service.register_student(
        "Петрова Мария Андреевна",
        "m.petrova@university.ru",
        "ИВТ-21",
    )
    student_3 = service.register_student(
        "Сидоров Павел Игоревич",
        "p.sidorov@university.ru",
        "ПИ-22",
    )

    programming = service.create_course("Программирование", 5, teacher_1.id)
    databases = service.create_course("Базы данных", 4, teacher_2.id)
    math = service.create_course("Математический анализ", 4, teacher_1.id)

    service.enroll_student(student_1.id, programming.id)
    service.enroll_student(student_1.id, databases.id)
    service.enroll_student(student_2.id, programming.id)
    service.enroll_student(student_2.id, math.id)
    service.enroll_student(student_3.id, databases.id)

    service.assign_grade(student_1.id, programming.id, 5)
    service.assign_grade(student_1.id, databases.id, 4)
    service.assign_grade(student_2.id, programming.id, 5)
    service.assign_grade(student_2.id, math.id, 5)
    service.assign_grade(student_3.id, databases.id, 3)


def main() -> None:
    parser = argparse.ArgumentParser(description="Университет — паттерны (ЛР №8)")
    parser.add_argument(
        "--mode",
        choices=("standard", "rating", "pass_fail"),
        default="standard",
        help="начальная стратегия оценивания",
    )
    parser.add_argument(
        "--empty",
        action="store_true",
        help="не заполнять приложение демонстрационными данными",
    )
    args = parser.parse_args()

    service, notifications, grade_logger, statistics = build_service(args.mode)
    if not args.empty:
        seed_demo(service)

    ConsoleUI(
        service,
        notifications,
        grade_logger,
        statistics,
    ).run()


if __name__ == "__main__":
    main()
