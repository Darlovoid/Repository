from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Message:
    """Сообщение чата — основная сущность варианта 1."""

    id: int
    sender: str
    text: str
    timestamp: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Message":
        return cls(
            id=int(data["id"]),
            sender=str(data["sender"]),
            text=str(data["text"]),
            timestamp=str(data["timestamp"]),
        )
