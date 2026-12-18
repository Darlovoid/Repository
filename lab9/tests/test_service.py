import pytest

from exceptions import NotFoundError, UnknownCommandError, ValidationError
from service import MessageService


def test_create_message(service: MessageService):
    message = service.create_message("  Алексей  ", "  Привет!  ")

    assert message.id == 1
    assert message.sender == "Алексей"
    assert message.text == "Привет!"
    assert message.timestamp


def test_create_message_validation(service: MessageService):
    with pytest.raises(ValidationError):
        service.create_message("", "Текст")

    with pytest.raises(ValidationError):
        service.create_message("Алексей", "   ")

    with pytest.raises(ValidationError):
        service.create_message("Алексей", "x" * 2001)


def test_get_update_delete_message(service: MessageService):
    message = service.create_message("Алексей", "Привет")

    assert service.get_message(message.id) == message

    updated = service.update_message(message.id, text="Обновлённый текст")
    assert updated.text == "Обновлённый текст"
    assert updated.sender == "Алексей"

    updated_sender = service.update_message(message.id, sender="Мария")
    assert updated_sender.sender == "Мария"

    assert service.delete_message(message.id) == message.id

    with pytest.raises(NotFoundError):
        service.get_message(message.id)


def test_update_requires_at_least_one_field(service: MessageService):
    message = service.create_message("Алексей", "Привет")

    with pytest.raises(ValidationError):
        service.update_message(message.id)


def test_history_and_invalid_limit(service: MessageService):
    for index in range(1, 6):
        service.create_message("user", f"message {index}")

    history = service.history(limit=2)
    assert [message.text for message in history] == ["message 4", "message 5"]

    with pytest.raises(ValidationError):
        service.history(limit=0)

    with pytest.raises(ValidationError):
        service.history(limit=501)


def test_handle_command_protocol(service: MessageService):
    created = service.handle_command(
        "create",
        {"sender": "Алексей", "text": "Привет"},
    )
    message_id = created["message"]["id"]

    list_response = service.handle_command("list", {})
    assert list_response["count"] == 1
    assert list_response["messages"][0]["text"] == "Привет"

    get_response = service.handle_command("get", {"id": message_id})
    assert get_response["message"]["id"] == message_id

    update_response = service.handle_command(
        "update",
        {"id": message_id, "text": "Новый текст"},
    )
    assert update_response["message"]["text"] == "Новый текст"

    history_response = service.handle_command("history", {"limit": 1})
    assert history_response["count"] == 1
    assert history_response["messages"][0]["text"] == "Новый текст"

    assert service.handle_command("ping", {}) == {"message": "pong"}

    delete_response = service.handle_command("delete", {"id": message_id})
    assert delete_response == {"deleted_id": message_id}


def test_handle_command_errors(service: MessageService):
    with pytest.raises(UnknownCommandError):
        service.handle_command("unknown", {})

    with pytest.raises(ValidationError):
        service.handle_command("get", {})

    with pytest.raises(ValidationError):
        service.handle_command("create", {"sender": "Алексей"})

    with pytest.raises(NotFoundError):
        service.handle_command("get", {"id": 999})
