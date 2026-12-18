import pytest

from exceptions import (
    DuplicateEmailError,
    EnrollmentNotFoundError,
    GroupNotFoundError,
    StudentNotFoundError,
    SubjectNotFoundError,
    ValidationError,
)
from service import StudentService

VALID_STUDENT = {
    "full_name": "Новиков Илья Андреевич",
    "group": "ИВТ-21",
    "course": 1,
    "email": "i.novikov@university.ru",
}


def test_create_student(service: StudentService):
    student = service.create_student(VALID_STUDENT)

    assert student.id == 11
    assert student.full_name == VALID_STUDENT["full_name"]
    assert student.average_grade == 0.0


def test_create_student_validation_errors(service: StudentService):
    with pytest.raises(ValidationError):
        service.create_student({**VALID_STUDENT, "course": 9})

    with pytest.raises(ValidationError):
        service.create_student({**VALID_STUDENT, "full_name": "   "})

    with pytest.raises(ValidationError):
        service.create_student({**VALID_STUDENT, "email": "wrong-email"})


def test_create_student_with_unknown_group(service: StudentService):
    with pytest.raises(GroupNotFoundError):
        service.create_student({**VALID_STUDENT, "group": "НЕТ-1"})


def test_duplicate_email(service: StudentService):
    with pytest.raises(DuplicateEmailError):
        service.create_student(
            {**VALID_STUDENT, "email": "A.IVANOV@UNIVERSITY.RU"}
        )


def test_get_missing_student(service: StudentService):
    with pytest.raises(StudentNotFoundError):
        service.get_student(999)


def test_filter_and_sort(service: StudentService):
    group_students = service.list_students(group="ИВТ-21")
    assert len(group_students) == 4

    best_students = service.list_students(sort_by="average_grade", order="desc")
    assert best_students[0].average_grade == 5.0
    assert best_students[-1].average_grade == 2.67


def test_patch_student(service: StudentService):
    updated = service.patch_student(1, {"group": "ПИ-22", "course": 3})

    assert updated.group == "ПИ-22"
    assert updated.course == 3
    assert updated.full_name == "Иванов Алексей Сергеевич"


def test_statistics(service: StudentService):
    statistics = service.get_statistics()

    assert statistics["students_count"] == 10
    assert statistics["excellent_students"] == 3


def test_enroll_student(service: StudentService):
    enrollments = service.enroll_student(
        1,
        {"subjects": [{"subject_id": 5, "grade": 5}]},
    )

    grades = {item.subject_id: item.grade for item in enrollments}
    assert grades[5] == 5
    assert grades[1] == 5


def test_enroll_student_with_unknown_subject_does_not_change_data(
    service: StudentService,
):
    before = {
        item.subject_id: item.grade
        for item in service.get_student_subjects(1)
    }

    with pytest.raises(SubjectNotFoundError):
        service.enroll_student(
            1,
            {
                "subjects": [
                    {"subject_id": 5, "grade": 5},
                    {"subject_id": 999, "grade": 4},
                ]
            },
        )

    after = {
        item.subject_id: item.grade
        for item in service.get_student_subjects(1)
    }
    assert after == before


def test_remove_subject(service: StudentService):
    service.remove_subject(1, 3)

    subjects = {item.subject_id for item in service.get_student_subjects(1)}
    assert 3 not in subjects

    with pytest.raises(EnrollmentNotFoundError):
        service.remove_subject(1, 999)
