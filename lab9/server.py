import argparse
import logging
import socket
import threading
from concurrent.futures import ThreadPoolExecutor

from exceptions import ChatError, ProtocolError
from protocol import Protocol
from repository import MessageRepository
from service import MessageService

logger = logging.getLogger("chat.server")


class ChatServer:
    """Многопоточный TCP-сервер чата."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 5000,
        service: MessageService | None = None,
    ) -> None:
        self.host = host
        self.port = port
        self.service = service or MessageService(MessageRepository())
        self.server_socket: socket.socket | None = None
        self.bound_port = port
        self._running = False
        self._executor: ThreadPoolExecutor | None = None
        self._clients: set[socket.socket] = set()
        self._clients_lock = threading.Lock()
        self._ready = threading.Event()

    def wait_ready(self, timeout: float = 3.0) -> bool:
        """Дождаться, пока сервер начнёт принимать подключения (удобно в тестах)."""
        return self._ready.wait(timeout)

    def start(self) -> None:
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind((self.host, self.port))
        server_socket.listen(20)
        server_socket.settimeout(1.0)

        self.server_socket = server_socket
        self.bound_port = server_socket.getsockname()[1]
        self._running = True
        self._executor = ThreadPoolExecutor(
            max_workers=20,
            thread_name_prefix="chat-client",
        )
        self._ready.set()
        logger.info("Server started on %s:%s", self.host, self.bound_port)

        try:
            while self._running:
                try:
                    connection, address = server_socket.accept()
                except socket.timeout:
                    continue
                except OSError:
                    break

                if not self._running:
                    connection.close()
                    break

                logger.info("Client connected: %s:%s", address[0], address[1])
                with self._clients_lock:
                    self._clients.add(connection)
                self._executor.submit(self._handle_client, connection, address)
        except KeyboardInterrupt:
            logger.info("Server stopped by KeyboardInterrupt")
        finally:
            self._running = False
            try:
                server_socket.close()
            except OSError:
                pass

            self._close_clients()
            if self._executor is not None:
                self._executor.shutdown(wait=True, cancel_futures=True)
                self._executor = None
            self.server_socket = None
            logger.info("Server stopped")

    def stop(self) -> None:
        """Остановить сервер и закрыть активные соединения."""
        self._running = False
        if self.server_socket is not None:
            try:
                self.server_socket.close()
            except OSError:
                pass
        self._close_clients()

    def _close_clients(self) -> None:
        with self._clients_lock:
            clients = list(self._clients)
            self._clients.clear()
        for connection in clients:
            try:
                connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                connection.close()
            except OSError:
                pass

    def _handle_client(
        self,
        connection: socket.socket,
        address: tuple[str, int],
    ) -> None:
        connection.settimeout(30.0)
        peer = f"{address[0]}:{address[1]}"
        buffer = b""

        try:
            while self._running:
                try:
                    chunk = connection.recv(4096)
                except socket.timeout:
                    logger.warning("Client timeout: %s", peer)
                    break
                except ConnectionResetError:
                    logger.warning("Connection reset by client: %s", peer)
                    break

                if not chunk:
                    logger.info("Client disconnected: %s", peer)
                    break

                buffer += chunk
                if len(buffer) > Protocol.MAX_MESSAGE_BYTES * 2:
                    logger.warning("Buffer overflow from client: %s", peer)
                    break

                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    if not line.strip():
                        continue
                    self._process_line(connection, line, peer)
        except (ConnectionResetError, BrokenPipeError, OSError) as error:
            logger.warning("Connection error with %s: %s", peer, error)
        except Exception as error:  # pragma: no cover - защита от падения потока
            logger.exception("Unexpected error in client thread %s: %s", peer, error)
        finally:
            with self._clients_lock:
                self._clients.discard(connection)
            try:
                connection.close()
            except OSError:
                pass
            logger.info("Client connection closed: %s", peer)

    def _process_line(
        self,
        connection: socket.socket,
        line: bytes,
        peer: str,
    ) -> None:
        request_id: str | None = None
        try:
            request = Protocol.decode_request(line)
            request_id = request.request_id
            logger.info(
                "Command from %s: %s (request_id=%s)",
                peer,
                request.command,
                request_id,
            )
            result = self.service.handle_command(request.command, request.data)
            connection.sendall(
                Protocol.encode_response(result, request_id=request_id)
            )
            logger.info("Command %s completed for %s", request.command, peer)
        except ProtocolError as error:
            logger.warning("Protocol error from %s: %s", peer, error)
            connection.sendall(
                Protocol.encode_error(
                    error.message,
                    code=error.code,
                    request_id=request_id,
                )
            )
        except ChatError as error:
            logger.warning("Request error from %s: %s", peer, error)
            connection.sendall(
                Protocol.encode_error(
                    error.message,
                    code=error.code,
                    request_id=request_id,
                )
            )
        except (BrokenPipeError, ConnectionResetError, OSError):
            raise
        except Exception as error:
            logger.exception("Internal error for %s: %s", peer, error)
            connection.sendall(
                Protocol.encode_error(
                    "Внутренняя ошибка сервера",
                    code="INTERNAL_ERROR",
                    request_id=request_id,
                )
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="TCP-сервер чата (ЛР №9, вариант 1)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    server = ChatServer(args.host, args.port)
    try:
        server.start()
    except KeyboardInterrupt:
        logger.info("Сервер остановлен вручную")
    finally:
        server.stop()


if __name__ == "__main__":
    main()
