import json

import pytest

from university.exceptions import NotFoundError, ValidationError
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
from university.repositories import JsonFileRepository
from university.service import UniversityService


def create_base_data(service: UniversityService):
    teacher = service.add_teacher(
        "Орлов Виктор Павлович",
        "orlov@university.ru",
        "ИТ",
        "Профессор",
    )
    student = service.add_student(
        "Иванов Алексей Сергеевич",
        "ivanov@university.ru",
        "ИВТ-21",
    )
    course = service.create_course("Программирование", 5)
    service.assign_teacher(course.id, teacher.id)
    service.enroll_student(student.id, course.id)
    return teacher, student, course


def test_add_student_and_teacher(service: UniversityService):
    teacher = service.add_teacher(
        "Орлов Виктор Павлович",
        "orlov@university.ru",
        "ИТ",
        "Профессор",
    )
    student = service.add_student(
        "Иванов Алексей Сергеевич",
        "ivanov@university.ru",
        "ИВТ-21",
    )

    assert teacher.id == 1
    assert student.id == 1
    assert service.get_student(student.id) == student
    assert service.get_teacher(teacher.id) == teacher


def test_duplicate_email_is_rejected(service: UniversityService):
    service.add_student("Иванов", "same@university.ru", "ИВТ-21")

    with pytest.raises(ValidationError):
        service.add_teacher("Орлов", "SAME@university.ru", "ИТ", "Профессор")


def test_assign_teacher_updates_course_and_notifies(
    service: UniversityService, notifier
):
    teacher, student, course = create_base_data(service)

    assert service.get_course(course.id).teacher_id == teacher.id
    assert any(
        message.recipient == teacher.email
        and "Программирование" in message.message
        for message in notifier.messages
    )


def test_enroll_student_and_reject_duplicate(
    service: UniversityService, notifier
):
    _, student, course = create_base_data(service)

    assert course.id in service.get_student(student.id).enrolled_course_ids
    assert any(
        message.recipient == student.email and "зачислены" in message.message
        for message in notifier.messages
    )

    with pytest.raises(ValidationError):
        service.enroll_student(student.id, course.id)


def test_assign_grade_requires_enrollment(service: UniversityService):
    service.add_student("Иванов", "ivanov@university.ru", "ИВТ-21")
    course = service.create_course("Базы данных", 4)

    with pytest.raises(ValidationError):
        service.assign_grade(1, course.id, 5)


def test_assign_grade_notifies_student(service: UniversityService, notifier):
    _, student, course = create_base_data(service)
    notifier.messages.clear()

    grade = service.assign_grade(student.id, course.id, 5, "Отлично")

    assert grade.value == 5
    assert service.list_grades() == [grade]
    assert len(notifier.messages) == 1
    assert notifier.messages[0].recipient == student.email
    assert "5" in notifier.messages[0].message


@pytest.mark.parametrize("value", [1, 6, 3.5, True])
def test_invalid_grade_values(service: UniversityService, value):
    _, student, course = create_base_data(service)

    with pytest.raises(ValidationError):
        service.assign_grade(student.id, course.id, value)


def test_missing_entities_raise_not_found(service: UniversityService):
    with pytest.raises(NotFoundError):
        service.get_student(999)

    with pytest.raises(NotFoundError):
        service.get_teacher(999)

    with pytest.raises(NotFoundError):
        service.get_course(999)


def test_report_text_and_json(service: UniversityService, repositories):
    _, student, course = create_base_data(service)
    second_course = service.create_course("Базы данных", 4)
    service.enroll_student(student.id, second_course.id)
    service.assign_grade(student.id, course.id, 5)
    service.assign_grade(student.id, second_course.id, 4)

    text_report = UniversityReportService(
        repositories["students"],
        repositories["teachers"],
        repositories["courses"],
        repositories["grades"],
        TextReportFormatter(),
    ).build_report()

    assert "Иванов Алексей Сергеевич" in text_report
    assert "4.50" in text_report
    assert "Орлов Виктор Павлович" in text_report

    json_report = UniversityReportService(
        repositories["students"],
        repositories["teachers"],
        repositories["courses"],
        repositories["grades"],
        JsonReportFormatter(),
    ).build_report()
    payload = json.loads(json_report)

    assert payload["title"] == "Отчёт по университету"
    assert payload["rows"][0]["Средний балл"] == "4.50"


def test_file_repository_is_substitutable(tmp_path):
    students_path = tmp_path / "students.json"
    teachers_path = tmp_path / "teachers.json"
    courses_path = tmp_path / "courses.json"
    grades_path = tmp_path / "grades.json"

    students = JsonFileRepository(students_path, Student.from_dict)
    teachers = JsonFileRepository(teachers_path, Teacher.from_dict)
    courses = JsonFileRepository(courses_path, Course.from_dict)
    grades = JsonFileRepository(grades_path, Grade.from_dict)

    notifier = EmailNotifier()
    service = UniversityService(students, teachers, courses, grades, notifier)
    teacher, student, course = create_base_data(service)
    service.assign_grade(student.id, course.id, 5)

    reopened_students = JsonFileRepository(students_path, Student.from_dict)
    assert reopened_students.get(student.id).full_name == "Иванов Алексей Сергеевич"

    reopened_grades = JsonFileRepository(grades_path, Grade.from_dict)
    assert len(reopened_grades.get_all()) == 1


def test_notifier_implementations_are_interchangeable():
    output: list[str] = []
    console = ConsoleNotifier(output.append)
    email = EmailNotifier(output.append)
    composite = CompositeNotifier([console, email])

    composite.send("student@university.ru", "Тема", "Текст")

    assert len(console.sent) == 1
    assert len(email.sent) == 1
    assert any("УВЕДОМЛЕНИЕ" in line for line in output)
    assert any("EMAIL" in line for line in output)
