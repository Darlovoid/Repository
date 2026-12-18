import argparse
import json
import socket
import uuid
from typing import Any

from exceptions import ProtocolError
from protocol import Protocol, Response


class ChatClient:
    """Консольный TCP-клиент чата."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 5000,
        timeout: float = 5.0,
    ) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self.sock: socket.socket | None = None
        self._buffer = b""

    def connect(self) -> None:
        self.sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
        self.sock.settimeout(self.timeout)
        self._buffer = b""

    def close(self) -> None:
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

    def send_request(
        self,
        command: str,
        data: dict[str, Any] | None = None,
        request_id: str | None = None,
    ) -> Response:
        if self.sock is None:
            raise ConnectionError("Клиент не подключён к серверу")
        request_id = request_id or uuid.uuid4().hex
        self.sock.sendall(Protocol.encode_request(command, data, request_id))
        raw = self._recv_line()
        response = Protocol.decode_response(raw)
        if response.request_id != request_id:
            raise ProtocolError("Идентификатор ответа не совпадает с запросом")
        return response

    def _recv_line(self) -> bytes:
        if self.sock is None:
            raise ConnectionError("Клиент не подключён к серверу")
        while b"\n" not in self._buffer:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("Соединение закрыто сервером")
            self._buffer += chunk
            if len(self._buffer) > Protocol.MAX_MESSAGE_BYTES * 2:
                raise ProtocolError("Превышен размер входящего буфера")
        line, self._buffer = self._buffer.split(b"\n", 1)
        return line

    def run(self) -> None:
        try:
            self.connect()
        except OSError as error:
            print(
                f"[ОШИБКА] Не удалось подключиться к {self.host}:{self.port}: {error}\n"
                "Убедитесь, что сервер запущен: python server.py"
            )
            return

        print(f"Подключено к серверу {self.host}:{self.port}")
        try:
            while True:
                print(
                    "\n========== ЧАТ-КЛИЕНТ ==========\n"
                    "1. Получить список сообщений\n"
                    "2. Получить сообщение по ID\n"
                    "3. Отправить сообщение\n"
                    "4. Изменить сообщение\n"
                    "5. Удалить сообщение\n"
                    "6. История сообщений\n"
                    "7. Ping\n"
                    "0. Выход"
                )
                choice = input("Введите команду: ").strip()

                try:
                    if choice == "1":
                        self._print_response(self.send_request("list"))
                    elif choice == "2":
                        message_id = self._ask_int("ID сообщения: ")
                        self._print_response(
                            self.send_request("get", {"id": message_id})
                        )
                    elif choice == "3":
                        sender = input("Отправитель: ").strip()
                        text = input("Текст: ").strip()
                        self._print_response(
                            self.send_request(
                                "create",
                                {"sender": sender, "text": text},
                            )
                        )
                    elif choice == "4":
                        message_id = self._ask_int("ID сообщения: ")
                        data: dict[str, Any] = {"id": message_id}
                        text = input("Новый текст (Enter — не менять): ").strip()
                        sender = input("Новый отправитель (Enter — не менять): ").strip()
                        if text:
                            data["text"] = text
                        if sender:
                            data["sender"] = sender
                        self._print_response(self.send_request("update", data))
                    elif choice == "5":
                        message_id = self._ask_int("ID сообщения: ")
                        self._print_response(
                            self.send_request("delete", {"id": message_id})
                        )
                    elif choice == "6":
                        raw_limit = input("Сколько последних сообщений? [50]: ").strip()
                        limit = int(raw_limit) if raw_limit else 50
                        self._print_response(
                            self.send_request("history", {"limit": limit})
                        )
                    elif choice == "7":
                        self._print_response(self.send_request("ping"))
                    elif choice == "0":
                        print("Клиент завершил работу")
                        break
                    else:
                        print("Неверный пункт меню")
                except (ConnectionError, socket.timeout, ProtocolError, OSError) as error:
                    print(f"[ОШИБКА СЕТИ] {error}")
                    break
                except ValueError as error:
                    print(f"[ОШИБКА ВВОДА] {error}")
        except (EOFError, KeyboardInterrupt):
            print("\nКлиент завершил работу")
        finally:
            self.close()

    @staticmethod
    def _ask_int(prompt: str) -> int:
        value = input(prompt).strip()
        try:
            return int(value)
        except ValueError as error:
            raise ValueError("ожидалось целое число") from error

    @staticmethod
    def _print_response(response: Response) -> None:
        if response.status == "ok":
            print(json.dumps(response.data, ensure_ascii=False, indent=2))
        else:
            print(f"[ОШИБКА] {response.error} (код: {response.code})")


def main() -> None:
    parser = argparse.ArgumentParser(description="TCP-клиент чата (ЛР №9, вариант 1)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args()
    ChatClient(args.host, args.port, args.timeout).run()


if __name__ == "__main__":
    main()
