import threading
from typing import Optional

from models import Message


class MessageRepository:
    """Потокобезопасное хранилище сообщений в памяти."""

    def __init__(self) -> None:
        self._messages: list[Message] = []
        self._lock = threading.RLock()
        self._next_id = 1

    def add(self, sender: str, text: str, timestamp: str) -> Message:
        with self._lock:
            message = Message(
                id=self._next_id,
                sender=sender,
                text=text,
                timestamp=timestamp,
            )
            self._messages.append(message)
            self._next_id += 1
            return message

    def get(self, message_id: int) -> Optional[Message]:
        with self._lock:
            for message in self._messages:
                if message.id == message_id:
                    return message
            return None

    def get_all(self) -> list[Message]:
        with self._lock:
            return list(self._messages)

    def update(self, message: Message) -> Optional[Message]:
        with self._lock:
            for index, current in enumerate(self._messages):
                if current.id == message.id:
                    self._messages[index] = message
                    return message
            return None

    def delete(self, message_id: int) -> bool:
        with self._lock:
            for index, message in enumerate(self._messages):
                if message.id == message_id:
                    del self._messages[index]
                    return True
            return False

    def get_history(self, limit: int = 50) -> list[Message]:
        """Специализированная операция варианта: последние limit сообщений."""
        with self._lock:
            if limit <= 0:
                return []
            return list(self._messages[-limit:])

    def count(self) -> int:
        with self._lock:
            return len(self._messages)
