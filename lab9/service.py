from dataclasses import replace
from datetime import datetime
from typing import Any

from exceptions import NotFoundError, UnknownCommandError, ValidationError
from models import Message
from repository import MessageRepository


class MessageService:
    """Бизнес-логика чата. Не зависит от сокетов и JSON-протокола."""

    def __init__(self, repository: MessageRepository) -> None:
        self.repository = repository

    # ------------------------------------------------------------------
    # Операции над сообщениями
    # ------------------------------------------------------------------
    def create_message(self, sender: str, text: str) -> Message:
        sender = self._required_text(sender, "sender", max_length=100)
        text = self._required_text(text, "text", max_length=2000)
        timestamp = datetime.now().isoformat(timespec="seconds")
        return self.repository.add(sender, text, timestamp)

    def get_message(self, message_id: int) -> Message:
        parsed_id = self._parse_positive_int(message_id, "id", "INVALID_ID")
        message = self.repository.get(parsed_id)
        if message is None:
            raise NotFoundError(
                f"Сообщение с ID {parsed_id} не найдено",
                code="MESSAGE_NOT_FOUND",
            )
        return message

    def list_messages(self) -> list[Message]:
        return self.repository.get_all()

    def update_message(
        self,
        message_id: int,
        text: str | None = None,
        sender: str | None = None,
    ) -> Message:
        current = self.get_message(message_id)
        if text is None and sender is None:
            raise ValidationError(
                "Нужно передать хотя бы одно поле: text или sender",
                code="MISSING_FIELD",
            )

        changes: dict[str, str] = {}
        if text is not None:
            changes["text"] = self._required_text(text, "text", max_length=2000)
        if sender is not None:
            changes["sender"] = self._required_text(sender, "sender", max_length=100)

        updated = replace(current, **changes)
        result = self.repository.update(updated)
        if result is None:
            raise NotFoundError(
                f"Сообщение с ID {current.id} не найдено",
                code="MESSAGE_NOT_FOUND",
            )
        return result

    def delete_message(self, message_id: int) -> int:
        parsed_id = self._parse_positive_int(message_id, "id", "INVALID_ID")
        if not self.repository.delete(parsed_id):
            raise NotFoundError(
                f"Сообщение с ID {parsed_id} не найдено",
                code="MESSAGE_NOT_FOUND",
            )
        return parsed_id

    def history(self, limit: int | str = 50) -> list[Message]:
        """Специализированная операция варианта: история сообщений."""
        parsed_limit = self._parse_positive_int(limit, "limit", "INVALID_LIMIT")
        if parsed_limit > 500:
            raise ValidationError(
                "Параметр limit не должен превышать 500",
                code="INVALID_LIMIT",
            )
        return self.repository.get_history(parsed_limit)

    # ------------------------------------------------------------------
    # Диспетчер команд протокола
    # ------------------------------------------------------------------
    def handle_command(self, command: str, data: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(command, str) or not command.strip():
            raise UnknownCommandError("Не указана команда", code="UNKNOWN_COMMAND")
        if not isinstance(data, dict):
            raise ValidationError("Поле data должно быть объектом", code="INVALID_DATA")

        command = command.strip().lower()

        if command == "list":
            messages = self.list_messages()
            return {
                "messages": [message.to_dict() for message in messages],
                "count": len(messages),
            }

        if command == "get":
            message = self.get_message(self._required(data, "id"))
            return {"message": message.to_dict()}

        if command == "create":
            message = self.create_message(
                self._required(data, "sender"),
                self._required(data, "text"),
            )
            return {"message": message.to_dict()}

        if command == "update":
            message = self.update_message(
                self._required(data, "id"),
                text=data.get("text"),
                sender=data.get("sender"),
            )
            return {"message": message.to_dict()}

        if command == "delete":
            deleted_id = self.delete_message(self._required(data, "id"))
            return {"deleted_id": deleted_id}

        if command == "history":
            messages = self.history(data.get("limit", 50))
            return {
                "messages": [message.to_dict() for message in messages],
                "count": len(messages),
            }

        if command == "ping":
            return {"message": "pong"}

        raise UnknownCommandError(
            f"Неизвестная команда: {command}",
            code="UNKNOWN_COMMAND",
        )

    # ------------------------------------------------------------------
    # Вспомогательные методы
    # ------------------------------------------------------------------
    @staticmethod
    def _required(data: dict[str, Any], field: str) -> Any:
        if field not in data:
            raise ValidationError(
                f"Отсутствует обязательное поле: {field}",
                code="MISSING_FIELD",
            )
        return data[field]

    @staticmethod
    def _required_text(value: Any, field: str, *, max_length: int) -> str:
        if not isinstance(value, str):
            raise ValidationError(
                f"Поле {field} должно быть строкой",
                code="INVALID_FIELD_TYPE",
            )
        normalized = value.strip()
        if not normalized:
            raise ValidationError(
                f"Поле {field} не может быть пустым",
                code="EMPTY_FIELD",
            )
        if len(normalized) > max_length:
            raise ValidationError(
                f"Поле {field} не должно быть длиннее {max_length} символов",
                code="FIELD_TOO_LONG",
            )
        return normalized

    @staticmethod
    def _parse_positive_int(value: Any, field: str, code: str) -> int:
        if isinstance(value, bool) or isinstance(value, float):
            raise ValidationError(
                f"Поле {field} должно быть целым положительным числом",
                code=code,
            )
        try:
            number = int(value)
        except (TypeError, ValueError) as error:
            raise ValidationError(
                f"Поле {field} должно быть целым положительным числом",
                code=code,
            ) from error
        if number <= 0:
            raise ValidationError(
                f"Поле {field} должно быть целым положительным числом",
                code=code,
            )
        return number
