class ChatError(Exception):
    """Базовое исключение приложения."""

    code = "CHAT_ERROR"

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code


class ProtocolError(ChatError):
    code = "PROTOCOL_ERROR"


class ValidationError(ChatError):
    code = "VALIDATION_ERROR"


class NotFoundError(ChatError):
    code = "MESSAGE_NOT_FOUND"


class UnknownCommandError(ChatError):
    code = "UNKNOWN_COMMAND"
