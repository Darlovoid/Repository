import json
from dataclasses import dataclass
from typing import Any

from exceptions import ProtocolError

MAX_MESSAGE_BYTES = 65536


@dataclass(frozen=True, slots=True)
class Request:
    command: str
    data: dict[str, Any]
    request_id: str | None = None


@dataclass(frozen=True, slots=True)
class Response:
    status: str
    data: dict[str, Any] | None = None
    error: str | None = None
    code: str | None = None
    request_id: str | None = None


class Protocol:
    """Прикладной JSON-протокол с разделителем строки (NDJSON)."""

    MAX_MESSAGE_BYTES = MAX_MESSAGE_BYTES

    @staticmethod
    def encode_request(
        command: str,
        data: dict[str, Any] | None = None,
        request_id: str | None = None,
    ) -> bytes:
        if not isinstance(command, str) or not command.strip():
            raise ProtocolError("Команда должна быть непустой строкой")
        payload = {
            "command": command.strip(),
            "data": dict(data or {}),
        }
        if request_id is not None:
            payload["request_id"] = str(request_id)
        return Protocol._encode(payload)

    @staticmethod
    def encode_response(
        data: dict[str, Any] | None = None,
        request_id: str | None = None,
    ) -> bytes:
        payload: dict[str, Any] = {
            "status": "ok",
            "data": dict(data or {}),
        }
        if request_id is not None:
            payload["request_id"] = str(request_id)
        return Protocol._encode(payload)

    @staticmethod
    def encode_error(
        error: str,
        code: str = "ERROR",
        request_id: str | None = None,
    ) -> bytes:
        payload: dict[str, Any] = {
            "status": "error",
            "error": str(error),
            "code": code,
        }
        if request_id is not None:
            payload["request_id"] = str(request_id)
        return Protocol._encode(payload)

    @staticmethod
    def decode_request(raw: bytes | str) -> Request:
        payload = Protocol._decode(raw)
        command = payload.get("command")
        if not isinstance(command, str) or not command.strip():
            raise ProtocolError("Отсутствует обязательное поле command")

        data = payload.get("data", {})
        if not isinstance(data, dict):
            raise ProtocolError("Поле data должно быть JSON-объектом")

        request_id = payload.get("request_id")
        if request_id is not None and not isinstance(request_id, str):
            raise ProtocolError("Поле request_id должно быть строкой")

        return Request(
            command=command.strip(),
            data=data,
            request_id=request_id,
        )

    @staticmethod
    def decode_response(raw: bytes | str) -> Response:
        payload = Protocol._decode(raw)
        status = payload.get("status")
        if status not in {"ok", "error"}:
            raise ProtocolError("Поле status должно быть ok или error")

        request_id = payload.get("request_id")
        if request_id is not None and not isinstance(request_id, str):
            raise ProtocolError("Поле request_id должно быть строкой")

        if status == "ok":
            data = payload.get("data", {})
            if not isinstance(data, dict):
                raise ProtocolError("Поле data должно быть JSON-объектом")
            return Response(
                status="ok",
                data=data,
                request_id=request_id,
            )

        error = payload.get("error")
        if not isinstance(error, str) or not error:
            raise ProtocolError("В ответе-ошибке отсутствует поле error")
        code = payload.get("code", "ERROR")
        return Response(
            status="error",
            error=error,
            code=str(code),
            request_id=request_id,
        )

    @staticmethod
    def _encode(payload: dict[str, Any]) -> bytes:
        try:
            text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        except (TypeError, ValueError) as error:
            raise ProtocolError(f"Не удалось сериализовать сообщение: {error}") from error
        encoded = text.encode("utf-8") + b"\n"
        if len(encoded) > MAX_MESSAGE_BYTES:
            raise ProtocolError("Размер сообщения превышает допустимый предел")
        return encoded

    @staticmethod
    def _decode(raw: bytes | str) -> dict[str, Any]:
        if isinstance(raw, bytes):
            if len(raw) > MAX_MESSAGE_BYTES:
                raise ProtocolError("Размер сообщения превышает допустимый предел")
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError as error:
                raise ProtocolError("Сообщение не является корректным UTF-8") from error
        elif isinstance(raw, str):
            text = raw
        else:
            raise ProtocolError("Сообщение должно быть строкой или байтами")

        text = text.strip()
        if not text:
            raise ProtocolError("Пустое сообщение")
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as error:
            raise ProtocolError(f"Некорректный JSON: {error.msg}") from error
        if not isinstance(payload, dict):
            raise ProtocolError("Корневой элемент JSON должен быть объектом")
        return payload
