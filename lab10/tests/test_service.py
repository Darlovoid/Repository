import pytest

from exceptions import StudentNotFoundError, ValidationError
from models import Student
from repository import StudentRepository
from seed import sample_students
from service import StudentService

VALID_STUDENT = {
    "full_name": "Новиков Илья Андреевич",
    "group": "ИВТ-23",
    "course": 1,
    "average_grade": 4.2,
    "email": "i.novikov@university.ru",
}


def test_create_student(service: StudentService):
    student = service.create_student(VALID_STUDENT)

    assert student.id == 1
    assert student.full_name == VALID_STUDENT["full_name"]
    assert service.get_student(1) == student


def test_create_student_validation_error(service: StudentService):
    with pytest.raises(ValidationError):
        service.create_student({**VALID_STUDENT, "average_grade": 7})

    with pytest.raises(ValidationError):
        service.create_student({**VALID_STUDENT, "full_name": "   "})


def test_get_missing_student_raises(service: StudentService):
    with pytest.raises(StudentNotFoundError):
        service.get_student(999)


def test_patch_student(service: StudentService):
    created = service.create_student(VALID_STUDENT)

    updated = service.patch_student(created.id, {"average_grade": 4.9})

    assert updated.average_grade == 4.9
    assert updated.full_name == created.full_name


def test_filter_and_sort_students():
    service = StudentService(StudentRepository(sample_students()))

    group_students = service.list_students(group="ивт-21")
    assert len(group_students) == 2
    assert {student.group for student in group_students} == {"ИВТ-21"}

    best_students = service.list_students(
        sort_by="average_grade",
        order="desc",
    )
    assert best_students[0].average_grade == 5.0
    assert best_students[-1].average_grade == 2.9


def test_statistics():
    service = StudentService(StudentRepository(sample_students()))

    statistics = service.get_statistics()

    assert statistics["students_count"] == 6
    assert statistics["average_grade"] == 4.27
    assert statistics["excellent_students"] == 3
    assert statistics["groups_count"] == 3


def test_student_model_to_dict():
    student = Student(
        id=1,
        full_name="Тест",
        group="Группа",
        course=2,
        average_grade=4.5,
        email="test@example.com",
    )

    assert student.to_dict()["email"] == "test@example.com"
