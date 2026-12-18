from dataclasses import replace

from models import Student
from repository import StudentRepository


def make_student(**overrides) -> Student:
    values = {
        "id": 0,
        "full_name": "Тестовый Студент",
        "group": "ТЕСТ-1",
        "course": 1,
        "average_grade": 4.0,
        "email": "test@university.ru",
    }
    values.update(overrides)
    return Student(**values)


def test_create_assigns_id_and_get_by_id(repository: StudentRepository):
    created = repository.create(make_student())

    assert created.id == 1
    assert repository.get_by_id(created.id) == created
    assert len(repository.get_all()) == 1


def test_update_and_delete_student(repository: StudentRepository):
    created = repository.create(make_student())
    updated = replace(created, average_grade=4.7)

    assert repository.update(updated) == updated
    assert repository.get_by_id(created.id).average_grade == 4.7

    assert repository.delete(created.id) is True
    assert repository.get_by_id(created.id) is None
    assert repository.get_all() == []


def test_email_exists_ignores_case_and_exclude_id(repository: StudentRepository):
    created = repository.create(make_student(email="Student@University.ru"))

    assert repository.email_exists("student@university.ru") is True
    assert repository.email_exists("STUDENT@UNIVERSITY.RU", exclude_id=created.id) is False
    assert repository.email_exists("other@university.ru") is False
