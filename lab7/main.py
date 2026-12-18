import argparse
from pathlib import Path

from university.interfaces import Notifier, ReportFormatter
from university.models import Course, Grade, Student, Teacher
from university.notifications import (
    CompositeNotifier,
    ConsoleNotifier,
    EmailNotifier,
)
from university.reports import (
    JsonReportFormatter,
    TextReportFormatter,
    UniversityReportService,
)
from university.repositories import InMemoryRepository, JsonFileRepository
from university.service import UniversityService
from university.ui import ConsoleUI

BASE_DIR = Path(__file__).resolve().parent


def build_repositories(storage: str, data_dir: Path):
    if storage == "file":
        data_dir.mkdir(parents=True, exist_ok=True)
        return (
            JsonFileRepository(data_dir / "students.json", Student.from_dict),
            JsonFileRepository(data_dir / "teachers.json", Teacher.from_dict),
            JsonFileRepository(data_dir / "courses.json", Course.from_dict),
            JsonFileRepository(data_dir / "grades.json", Grade.from_dict),
        )
    return (
        InMemoryRepository(),
        InMemoryRepository(),
        InMemoryRepository(),
        InMemoryRepository(),
    )


def build_notifier(kind: str) -> Notifier:
    console = ConsoleNotifier()
    email = EmailNotifier(output_fn=print)
    if kind == "email":
        return email
    if kind == "both":
        return CompositeNotifier([console, email])
    return console


def build_formatter(kind: str) -> ReportFormatter:
    if kind == "json":
        return JsonReportFormatter()
    return TextReportFormatter()


def seed_demo(service: UniversityService) -> None:
    if service.list_students():
        return

    teacher_1 = service.add_teacher(
        "Орлов Виктор Павлович",
        "v.orlov@university.ru",
        "Информационные технологии",
        "Профессор",
    )
    teacher_2 = service.add_teacher(
        "Соколов Андрей Петрович",
        "a.sokolov@university.ru",
        "Программная инженерия",
        "Доцент",
    )

    student_1 = service.add_student(
        "Иванов Алексей Сергеевич",
        "a.ivanov@university.ru",
        "ИВТ-21",
    )
    student_2 = service.add_student(
        "Петрова Мария Андреевна",
        "m.petrova@university.ru",
        "ИВТ-21",
    )
    student_3 = service.add_student(
        "Сидоров Павел Игоревич",
        "p.sidorov@university.ru",
        "ПИ-22",
    )

    programming = service.create_course("Программирование", 5)
    databases = service.create_course("Базы данных", 4)
    math = service.create_course("Математический анализ", 4)

    service.assign_teacher(programming.id, teacher_1.id)
    service.assign_teacher(databases.id, teacher_2.id)
    service.assign_teacher(math.id, teacher_1.id)

    service.enroll_student(student_1.id, programming.id)
    service.enroll_student(student_1.id, databases.id)
    service.enroll_student(student_2.id, programming.id)
    service.enroll_student(student_2.id, math.id)
    service.enroll_student(student_3.id, databases.id)

    service.assign_grade(student_1.id, programming.id, 5, "Отличная работа")
    service.assign_grade(student_1.id, databases.id, 4)
    service.assign_grade(student_2.id, programming.id, 5)
    service.assign_grade(student_2.id, math.id, 5)
    service.assign_grade(student_3.id, databases.id, 3)


def main() -> None:
    parser = argparse.ArgumentParser(description="Университет — SOLID-версия (ЛР №7)")
    parser.add_argument(
        "--storage",
        choices=("memory", "file"),
        default="memory",
        help="реализация Repository",
    )
    parser.add_argument(
        "--notifier",
        choices=("console", "email", "both"),
        default="console",
        help="реализация Notification",
    )
    parser.add_argument(
        "--formatter",
        choices=("text", "json"),
        default="text",
        help="формат отчёта",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=BASE_DIR / "data",
        help="каталог JSON-файлов для --storage file",
    )
    parser.add_argument(
        "--empty",
        action="store_true",
        help="не заполнять приложение демонстрационными данными",
    )
    args = parser.parse_args()

    students, teachers, courses, grades = build_repositories(
        args.storage, args.data_dir
    )
    notifier = build_notifier(args.notifier)
    service = UniversityService(students, teachers, courses, grades, notifier)
    if not args.empty:
        seed_demo(service)

    report_service = UniversityReportService(
        students,
        teachers,
        courses,
        grades,
        build_formatter(args.formatter),
    )
    ConsoleUI(service, report_service).run()


if __name__ == "__main__":
    main()
