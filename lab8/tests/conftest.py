import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from patterns.factory import UserFactory  # noqa: E402
from patterns.models import Course, Grade, Student, Teacher  # noqa: E402
from patterns.observers import (  # noqa: E402
    GradeLoggerObserver,
    GradeSubject,
    StatisticsObserver,
    StudentNotificationObserver,
)
from patterns.repository import InMemoryRepository  # noqa: E402
from patterns.service import UniversityService  # noqa: E402
from patterns.strategies import StandardGrading  # noqa: E402


@pytest.fixture
def repositories():
    return {
        "students": InMemoryRepository(),
        "teachers": InMemoryRepository(),
        "courses": InMemoryRepository(),
        "grades": InMemoryRepository(),
    }


@pytest.fixture
def subject() -> GradeSubject:
    return GradeSubject()


@pytest.fixture
def notifications() -> StudentNotificationObserver:
    return StudentNotificationObserver()


@pytest.fixture
def grade_logger() -> GradeLoggerObserver:
    return GradeLoggerObserver()


@pytest.fixture
def statistics() -> StatisticsObserver:
    return StatisticsObserver()


@pytest.fixture
def service(
    repositories,
    subject,
    notifications,
    grade_logger,
    statistics,
) -> UniversityService:
    subject.attach(notifications)
    subject.attach(grade_logger)
    subject.attach(statistics)
    return UniversityService(
        students=repositories["students"],
        teachers=repositories["teachers"],
        courses=repositories["courses"],
        grades=repositories["grades"],
        factory=UserFactory(),
        strategy=StandardGrading(),
        subject=subject,
    )
