import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from repository import MessageRepository  # noqa: E402
from service import MessageService  # noqa: E402


@pytest.fixture
def repository() -> MessageRepository:
    return MessageRepository()


@pytest.fixture
def service(repository: MessageRepository) -> MessageService:
    return MessageService(repository)
