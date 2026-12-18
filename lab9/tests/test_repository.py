from concurrent.futures import ThreadPoolExecutor

from models import Message
from repository import MessageRepository


def test_add_and_get_message(repository: MessageRepository):
    created = repository.add("Алексей", "Привет", "2026-12-18T10:00:00")

    assert created.id == 1
    assert repository.get(1) == created
    assert repository.get_all() == [created]
    assert repository.count() == 1


def test_update_and_delete_message(repository: MessageRepository):
    created = repository.add("Алексей", "Привет", "2026-12-18T10:00:00")
    updated = Message(
        id=created.id,
        sender="Алексей",
        text="Привет, мир!",
        timestamp=created.timestamp,
    )

    assert repository.update(updated) == updated
    assert repository.get(created.id).text == "Привет, мир!"
    assert repository.update(
        Message(999, "Нет", "Нет", "2026-12-18T10:00:00")
    ) is None

    assert repository.delete(created.id) is True
    assert repository.get(created.id) is None
    assert repository.delete(created.id) is False


def test_history_returns_last_messages_in_order(repository: MessageRepository):
    for index in range(1, 6):
        repository.add("user", f"message {index}", f"2026-12-18T10:00:0{index}")

    history = repository.get_history(limit=3)

    assert [message.text for message in history] == [
        "message 3",
        "message 4",
        "message 5",
    ]
    assert repository.get_history(limit=0) == []
    assert len(repository.get_history(limit=100)) == 5


def test_repository_is_thread_safe(repository: MessageRepository):
    def add_messages(worker: int) -> None:
        for index in range(20):
            repository.add(f"worker-{worker}", f"message {index}", "2026-12-18T10:00:00")

    with ThreadPoolExecutor(max_workers=10) as executor:
        list(executor.map(add_messages, range(10)))

    messages = repository.get_all()
    assert len(messages) == 200
    assert len({message.id for message in messages}) == 200
