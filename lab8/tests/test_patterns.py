import pytest

from patterns.exceptions import RepositoryError, ValidationError
from patterns.factory import UserFactory
from patterns.models import EventType, GradingMode, Student, Teacher, UserRole
from patterns.observers import GradeSubject
from patterns.repository import InMemoryRepository
from patterns.service import UniversityService
from patterns.strategies import (
    GradingStrategyFactory,
    PassFailGrading,
    RatingGrading,
    StandardGrading,
)


class FakeObserver:
    def __init__(self) -> None:
        self.events = []

    def update(self, event) -> None:
        self.events.append(event)


def create_base_data(service: UniversityService):
    teacher = service.register_teacher(
        "Орлов Виктор Павлович",
        "orlov@university.ru",
        "ИТ",
        "Профессор",
    )
    student = service.register_student(
        "Иванов Алексей Сергеевич",
        "ivanov@university.ru",
        "ИВТ-21",
    )
    course = service.create_course("Программирование", 5, teacher.id)
    service.enroll_student(student.id, course.id)
    return teacher, student, course


# ----------------------------------------------------------------------
# Repository
# ----------------------------------------------------------------------
def test_repository_crud():
    repository = InMemoryRepository()
    created = repository.add(
        Student(
            id=0,
            full_name="Иванов",
            email="ivanov@university.ru",
            group="ИВТ-21",
        )
    )

    assert created.id == 1
    assert repository.get(1) == created
    assert repository.get_all() == [created]

    updated = repository.update(
        Student(
            id=1,
            full_name="Иванов Алексей",
            email="ivanov@university.ru",
            group="ИВТ-21",
        )
    )
    assert repository.get(1).full_name == "Иванов Алексей"
    assert repository.delete(1) is True
    assert repository.get(1) is None
    assert repository.delete(1) is False
    assert updated.id == 1


def test_repository_duplicate_id():
    repository = InMemoryRepository()
    repository.add(Student(1, "Иванов", "i@university.ru", "ИВТ-21"))

    with pytest.raises(RepositoryError):
        repository.add(Student(1, "Петров", "p@university.ru", "ИВТ-21"))


# ----------------------------------------------------------------------
# Factory
# ----------------------------------------------------------------------
def test_user_factory_creates_student_and_teacher():
    student = UserFactory.create(
        UserRole.STUDENT,
        "Иванов Алексей",
        "IVANOV@UNIVERSITY.RU",
        group="ИВТ-21",
    )
    teacher = UserFactory.create(
        "teacher",
        "Орлов Виктор",
        "orlov@university.ru",
        department="ИТ",
        position="Профессор",
    )

    assert isinstance(student, Student)
    assert student.group == "ИВТ-21"
    assert student.email == "ivanov@university.ru"
    assert isinstance(teacher, Teacher)
    assert teacher.department == "ИТ"
    assert teacher.position == "Профессор"


def test_user_factory_rejects_unknown_role_and_missing_details():
    with pytest.raises(ValidationError):
        UserFactory.create("admin", "Админ", "admin@university.ru")

    with pytest.raises(ValidationError):
        UserFactory.create(UserRole.STUDENT, "Иванов", "i@university.ru")

    with pytest.raises(ValidationError):
        UserFactory.create(UserRole.TEACHER, "Орлов", "o@university.ru")


# ----------------------------------------------------------------------
# Strategy
# ----------------------------------------------------------------------
def test_strategies_give_different_results_for_same_grade():
    standard = StandardGrading().evaluate(4)
    rating = RatingGrading().evaluate(4)
    pass_fail = PassFailGrading().evaluate(4)

    assert standard.text == "хорошо"
    assert standard.passed is True
    assert rating.text == "80/100 — хороший рейтинг"
    assert rating.score == 80
    assert pass_fail.text == "зачтено"
    assert pass_fail.passed is True

    assert len({standard.text, rating.text, pass_fail.text}) == 3


def test_pass_fail_strategy_for_low_grade():
    result = PassFailGrading().evaluate(2)

    assert result.text == "не зачтено"
    assert result.passed is False


def test_grading_strategy_factory():
    assert isinstance(GradingStrategyFactory.create("standard"), StandardGrading)
    assert isinstance(GradingStrategyFactory.create(GradingMode.RATING), RatingGrading)
    assert isinstance(
        GradingStrategyFactory.create("pass_fail"),
        PassFailGrading,
    )

    with pytest.raises(ValidationError):
        GradingStrategyFactory.create("unknown")


def test_invalid_grade_rejected_by_strategy():
    for value in (1, 6, 4.5, True):
        with pytest.raises(ValidationError):
            StandardGrading().evaluate(value)


# ----------------------------------------------------------------------
# Service + Strategy
# ----------------------------------------------------------------------
def test_service_assign_grade_uses_current_strategy(service: UniversityService):
    _, student, course = create_base_data(service)

    grade_standard = service.assign_grade(student.id, course.id, 4)
    assert grade_standard.result_text == "хорошо"
    assert grade_standard.mode is GradingMode.STANDARD

    service.set_strategy(RatingGrading())
    grade_rating = service.assign_grade(student.id, course.id, 4)
    assert "80/100" in grade_rating.result_text
    assert grade_rating.mode is GradingMode.RATING

    service.set_strategy(PassFailGrading())
    grade_pass = service.assign_grade(student.id, course.id, 3)
    assert grade_pass.result_text == "зачтено"
    assert grade_pass.mode is GradingMode.PASS_FAIL


def test_service_rejects_grade_for_not_enrolled_student(service: UniversityService):
    student = service.register_student(
        "Сидоров Павел",
        "sidorov@university.ru",
        "ПИ-22",
    )
    course = service.create_course("Базы данных", 4)

    with pytest.raises(ValidationError):
        service.assign_grade(student.id, course.id, 5)


def test_service_update_grade_emits_updated_event(
    service: UniversityService,
    grade_logger,
):
    _, student, course = create_base_data(service)
    grade = service.assign_grade(student.id, course.id, 3)

    updated = service.update_grade(grade.id, 5)

    assert updated.value == 5
    assert updated.result_text == "отлично"
    assert any(
        record["event"] == EventType.GRADE_UPDATED.value
        for record in grade_logger.records
    )


# ----------------------------------------------------------------------
# Observer
# ----------------------------------------------------------------------
def test_observer_notifies_all_three_components(
    service: UniversityService,
    notifications,
    grade_logger,
    statistics,
):
    _, student, course = create_base_data(service)

    grade = service.assign_grade(student.id, course.id, 5)

    assert len(notifications.notifications) == 1
    notification = notifications.notifications[0]
    assert notification["recipient"] == student.email
    assert "Программирование" in notification["message"]

    assert len(grade_logger.records) == 1
    assert grade_logger.records[0]["event"] == EventType.GRADE_ASSIGNED.value
    assert grade_logger.records[0]["grade_id"] == grade.id

    stats = statistics.get_statistics()
    assert stats["total_events"] == 1
    assert stats["passed"] == 1
    assert stats["failed"] == 0
    assert stats["average_grade"] == 5.0
    assert stats["by_mode"] == {"standard": 1}


def test_statistics_observer_handles_failed_grade(service: UniversityService, statistics):
    _, student, course = create_base_data(service)

    service.assign_grade(student.id, course.id, 2)

    stats = statistics.get_statistics()
    assert stats["failed"] == 1
    assert stats["passed"] == 0
    assert stats["average_grade"] == 2.0


def test_attach_and_detach_observer(service: UniversityService):
    _, student, course = create_base_data(service)
    fake = FakeObserver()
    service.attach_observer(fake)

    service.assign_grade(student.id, course.id, 4)
    assert len(fake.events) == 1
    assert fake.events[0].event_type is EventType.GRADE_ASSIGNED

    service.detach_observer(fake)
    service.assign_grade(student.id, course.id, 5)
    assert len(fake.events) == 1


def test_grade_requires_enrolled_student_and_existing_entities(service: UniversityService):
    _, student, course = create_base_data(service)

    with pytest.raises(ValidationError):
        service.assign_grade(student.id, course.id, 5.5)

    with pytest.raises(ValidationError):
        service.assign_grade(student.id, course.id, 1)

    with pytest.raises(Exception) as error:
        service.assign_grade(999, course.id, 5)
    assert "не найден" in str(error.value)
