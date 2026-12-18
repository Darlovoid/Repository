import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from university.notifications import NotificationMessage  # noqa: E402
from university.repositories import InMemoryRepository  # noqa: E402
from university.service import UniversityService  # noqa: E402


class FakeNotifier:
    def __init__(self) -> None:
        self.messages: list[NotificationMessage] = []

    def send(self, recipient: str, subject: str, message: str) -> None:
        self.messages.append(NotificationMessage(recipient, subject, message))


@pytest.fixture
def repositories():
    return {
        "students": InMemoryRepository(),
        "teachers": InMemoryRepository(),
        "courses": InMemoryRepository(),
        "grades": InMemoryRepository(),
    }


@pytest.fixture
def notifier() -> FakeNotifier:
    return FakeNotifier()


@pytest.fixture
def service(repositories, notifier) -> UniversityService:
    return UniversityService(
        repositories["students"],
        repositories["teachers"],
        repositories["courses"],
        repositories["grades"],
        notifier,
    )
