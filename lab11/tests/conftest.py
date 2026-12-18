import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402
from cache import InMemoryScheduleCache  # noqa: E402
from db import init_db  # noqa: E402
from repository import LessonRepository, StudentRepository  # noqa: E402
from service import StudentService  # noqa: E402


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    path = tmp_path / "test_university.db"
    init_db(path, seed=True)
    return path


@pytest.fixture
def repository(db_path: Path) -> StudentRepository:
    return StudentRepository(db_path)


@pytest.fixture
def lesson_repository(db_path: Path) -> LessonRepository:
    return LessonRepository(db_path)


@pytest.fixture
def service(repository: StudentRepository) -> StudentService:
    return StudentService(repository)


@pytest.fixture
def cache() -> InMemoryScheduleCache:
    return InMemoryScheduleCache()


@pytest.fixture
def app(db_path: Path, cache: InMemoryScheduleCache):
    application = create_app(
        db_path,
        cache=cache,
        initialize_db=False,
    )
    application.config.update(TESTING=True)
    return application


@pytest.fixture
def client(app):
    return app.test_client()
