import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402
from repository import StudentRepository  # noqa: E402
from service import StudentService  # noqa: E402


@pytest.fixture
def repository() -> StudentRepository:
    return StudentRepository()


@pytest.fixture
def service(repository: StudentRepository) -> StudentService:
    return StudentService(repository)


@pytest.fixture
def app():
    application = create_app(seed=True)
    application.config.update(TESTING=True)
    return application


@pytest.fixture
def client(app):
    return app.test_client()
