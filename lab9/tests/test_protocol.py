import pytest

from exceptions import ProtocolError
from protocol import MAX_MESSAGE_BYTES, Protocol


def test_encode_and_decode_request_with_request_id():
    raw = Protocol.encode_request(
        "create",
        {"sender": "Алексей", "text": "Привет"},
        request_id="req-1",
    )

    assert raw.endswith(b"\n")
    request = Protocol.decode_request(raw)

    assert request.command == "create"
    assert request.data == {"sender": "Алексей", "text": "Привет"}
    assert request.request_id == "req-1"


def test_encode_and_decode_success_response():
    raw = Protocol.encode_response({"message": "pong"}, request_id="req-2")

    response = Protocol.decode_response(raw)

    assert response.status == "ok"
    assert response.data == {"message": "pong"}
    assert response.request_id == "req-2"
    assert response.error is None


def test_encode_and_decode_error_response():
    raw = Protocol.encode_error(
        "Сообщение не найдено",
        code="MESSAGE_NOT_FOUND",
        request_id="req-3",
    )

    response = Protocol.decode_response(raw)

    assert response.status == "error"
    assert response.error == "Сообщение не найдено"
    assert response.code == "MESSAGE_NOT_FOUND"
    assert response.request_id == "req-3"


def test_request_default_data_is_empty_dict():
    request = Protocol.decode_request(Protocol.encode_request("list"))

    assert request.data == {}
    assert request.request_id is None


@pytest.mark.parametrize(
    "raw",
    [
        b"{not json}",
        b"[]",
        b'"text"',
        b"{}",
        b'{"command": ""}',
        b'{"command": "list", "data": []}',
    ],
)
def test_invalid_request_raises_protocol_error(raw):
    with pytest.raises(ProtocolError):
        Protocol.decode_request(raw)


def test_invalid_response_raises_protocol_error():
    with pytest.raises(ProtocolError):
        Protocol.decode_response('{"status": "unknown"}')

    with pytest.raises(ProtocolError):
        Protocol.decode_response('{"status": "error"}')

    with pytest.raises(ProtocolError):
        Protocol.decode_response('{"status": "ok", "data": []}')


def test_empty_command_and_oversized_message_rejected():
    with pytest.raises(ProtocolError):
        Protocol.encode_request("   ")

    with pytest.raises(ProtocolError):
        Protocol.decode_request(b"x" * (MAX_MESSAGE_BYTES + 1))

    with pytest.raises(ProtocolError):
        Protocol.decode_request(b"   \n")


def test_non_utf8_rejected():
    with pytest.raises(ProtocolError):
        Protocol.decode_request(b"\xff\xfe")
