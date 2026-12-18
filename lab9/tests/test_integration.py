import socket
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from client import ChatClient
from exceptions import ProtocolError
from protocol import Protocol, Response
from server import ChatServer


@pytest.fixture
def running_server():
    server = ChatServer(host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.start, daemon=True)
    thread.start()
    assert server.wait_ready(3.0), "Сервер не запустился"
    yield server
    server.stop()
    thread.join(timeout=3.0)
    assert not thread.is_alive()


def connect(server: ChatServer) -> socket.socket:
    sock = socket.create_connection(
        ("127.0.0.1", server.bound_port),
        timeout=3.0,
    )
    sock.settimeout(3.0)
    return sock


def send_request(
    sock: socket.socket,
    command: str,
    data: dict | None = None,
    request_id: str | None = None,
) -> Response:
    sock.sendall(Protocol.encode_request(command, data, request_id))
    buffer = b""
    while b"\n" not in buffer:
        chunk = sock.recv(4096)
        if not chunk:
            raise ConnectionError("Сервер закрыл соединение")
        buffer += chunk
    line, _, _ = buffer.partition(b"\n")
    return Protocol.decode_response(line)


def test_tcp_full_scenario(running_server: ChatServer):
    sock = connect(running_server)
    try:
        response = send_request(sock, "list", {}, request_id="req-list")
        assert response.status == "ok"
        assert response.data == {"messages": [], "count": 0}
        assert response.request_id == "req-list"

        created = send_request(
            sock,
            "create",
            {"sender": "Алексей", "text": "Привет"},
            request_id="req-create",
        )
        assert created.status == "ok"
        message_id = created.data["message"]["id"]
        assert created.data["message"]["text"] == "Привет"
        assert created.request_id == "req-create"

        fetched = send_request(sock, "get", {"id": message_id})
        assert fetched.data["message"]["id"] == message_id

        updated = send_request(
            sock,
            "update",
            {"id": message_id, "text": "Привет, мир!"},
        )
        assert updated.data["message"]["text"] == "Привет, мир!"

        history = send_request(sock, "history", {"limit": 1})
        assert history.data["count"] == 1
        assert history.data["messages"][0]["text"] == "Привет, мир!"

        ping = send_request(sock, "ping")
        assert ping.data == {"message": "pong"}

        deleted = send_request(sock, "delete", {"id": message_id})
        assert deleted.data == {"deleted_id": message_id}

        missing = send_request(sock, "get", {"id": message_id})
        assert missing.status == "error"
        assert missing.code == "MESSAGE_NOT_FOUND"
    finally:
        sock.close()


def test_tcp_malformed_json_and_unknown_command(running_server: ChatServer):
    sock = connect(running_server)
    try:
        sock.sendall(b"{not valid json}\n")
        raw = sock.recv(4096)
        response = Protocol.decode_response(raw.strip())

        assert response.status == "error"
        assert response.code == "PROTOCOL_ERROR"

        unknown = send_request(sock, "unknown", {})
        assert unknown.status == "error"
        assert unknown.code == "UNKNOWN_COMMAND"

        # Соединение остаётся рабочим после ошибочных запросов.
        assert send_request(sock, "ping").status == "ok"
    finally:
        sock.close()


def test_three_clients_work_simultaneously(running_server: ChatServer):
    def client_task(index: int) -> dict:
        sock = connect(running_server)
        try:
            response = send_request(
                sock,
                "create",
                {"sender": f"client-{index}", "text": f"message-{index}"},
            )
            assert response.status == "ok"
            return response.data["message"]
        finally:
            sock.close()

    with ThreadPoolExecutor(max_workers=3) as executor:
        created = list(executor.map(client_task, range(1, 4)))

    assert {message["sender"] for message in created} == {
        "client-1",
        "client-2",
        "client-3",
    }

    sock = connect(running_server)
    try:
        listing = send_request(sock, "list")
        assert listing.status == "ok"
        assert listing.data["count"] == 3
    finally:
        sock.close()


def test_chat_client_integration(running_server: ChatServer):
    client = ChatClient(
        host="127.0.0.1",
        port=running_server.bound_port,
        timeout=3.0,
    )
    client.connect()
    try:
        response = client.send_request("create", {"sender": "Клиент", "text": "Тест"})
        assert response.status == "ok"
        assert response.request_id is not None

        ping = client.send_request("ping")
        assert ping.status == "ok"
        assert ping.data == {"message": "pong"}
    finally:
        client.close()


def test_client_detects_closed_connection(running_server: ChatServer):
    client = ChatClient(
        host="127.0.0.1",
        port=running_server.bound_port,
        timeout=3.0,
    )
    client.connect()
    client.close()

    with pytest.raises(ConnectionError):
        client.send_request("ping")


class DummySocket:
    def sendall(self, data: bytes) -> None:
        pass


def test_protocol_request_id_mismatch_is_rejected():
    # Проверяем логику клиента без реального сервера через подмену сокета.
    client = ChatClient()
    client.sock = DummySocket()  # type: ignore[assignment]
    client._recv_line = lambda: Protocol.encode_response(
        {"message": "pong"},
        request_id="wrong-id",
    )

    with pytest.raises(ProtocolError):
        client.send_request("ping", request_id="expected-id")
