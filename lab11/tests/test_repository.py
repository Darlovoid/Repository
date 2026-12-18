import sqlite3
from dataclasses import replace

import pytest

from models import Student
from repository import LessonRepository, StudentRepository


def make_student(**overrides) -> Student:
    values = {
        "id": 0,
        "full_name": "Тестовый Студент",
        "group": "ИВТ-21",
        "course": 2,
        "average_grade": 0.0,
        "email": "test.student@university.ru",
    }
    values.update(overrides)
    return Student(**values)


def test_get_all_students_from_database(repository: StudentRepository):
    students = repository.get_all()

    assert len(students) == 10
    assert students[0].full_name == "Иванов Алексей Сергеевич"
    assert students[0].group == "ИВТ-21"
    assert students[0].average_grade == 4.67


def test_get_by_id_and_missing(repository: StudentRepository):
    assert repository.get_by_id(1) is not None
    assert repository.get_by_id(999) is None


def test_filter_sort_and_grade_range(repository: StudentRepository):
    group_students = repository.get_all(group="ивт-21")
    assert len(group_students) == 4
    assert {student.group for student in group_students} == {"ИВТ-21"}

    course_students = repository.get_all(course=3)
    assert len(course_students) == 3

    best_students = repository.get_all(
        min_grade=4.5,
        sort_by="average_grade",
        order="desc",
    )
    assert [student.average_grade for student in best_students] == [
        5.0,
        4.67,
        4.67,
    ]


def test_create_update_delete_student(repository: StudentRepository):
    group_id = repository.get_group_id("ИВТ-21")
    assert group_id is not None

    created = repository.create(make_student(), group_id)
    assert created.id == 11
    assert created.average_grade == 0.0

    updated = repository.update(
        replace(created, full_name="Изменённый Студент", course=3),
        group_id,
    )
    assert updated is not None
    assert updated.full_name == "Изменённый Студент"
    assert updated.course == 3

    assert repository.delete(created.id) is True
    assert repository.get_by_id(created.id) is None


def test_email_exists(repository: StudentRepository):
    assert repository.email_exists("A.IVANOV@UNIVERSITY.RU") is True
    assert repository.email_exists("a.ivanov@university.ru", exclude_id=1) is False
    assert repository.email_exists("nobody@university.ru") is False


def test_enrollments_and_subject_ids(repository: StudentRepository):
    enrollments = repository.get_enrollments(1)

    assert len(enrollments) == 3
    assert {item.subject_id for item in enrollments} == {1, 2, 3}
    assert repository.get_subject_ids([1, 2, 5]) == {1, 2, 5}
    assert repository.get_subject_ids([999]) == set()


def test_transaction_rolls_back_all_changes(repository: StudentRepository):
    before = {
        item.subject_id: item.grade for item in repository.get_enrollments(1)
    }

    with pytest.raises(sqlite3.IntegrityError):
        repository.upsert_enrollments(1, [(1, 3), (999, 5)])

    after = {
        item.subject_id: item.grade for item in repository.get_enrollments(1)
    }
    assert after == before


def test_lesson_repository(lesson_repository: LessonRepository):
    lessons = lesson_repository.get_by_group("ИВТ-21")

    assert lesson_repository.group_exists("ИВТ-21") is True
    assert lesson_repository.group_exists("НЕТ-1") is False
    assert len(lessons) == 2
    assert lessons[0].weekday == "Понедельник"
    assert lessons[0].subject == "Математический анализ"


def test_statistics_query(repository: StudentRepository):
    statistics = repository.get_statistics()

    assert statistics == {
        "students_count": 10,
        "average_grade": 4.1,
        "min_grade": 2.67,
        "max_grade": 5.0,
        "excellent_students": 3,
        "groups_count": 3,
    }
