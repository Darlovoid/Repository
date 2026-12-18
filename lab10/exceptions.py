class ServiceError(Exception):
    """Базовое исключение бизнес-логики.

    Каждое исключение содержит HTTP-код и машиночитаемый код ошибки,
    чтобы HTTP-слой мог единообразно сформировать JSON-ответ.
    """

    status_code: int = 400
    code: str = "SERVICE_ERROR"

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code


class ValidationError(ServiceError):
    """Некорректные входные данные."""

    status_code = 400
    code = "VALIDATION_ERROR"


class StudentNotFoundError(ServiceError):
    """Студент с указанным ID отсутствует."""

    status_code = 404
    code = "STUDENT_NOT_FOUND"


class DuplicateEmailError(ServiceError):
    """Email уже используется другим студентом."""

    status_code = 409
    code = "DUPLICATE_EMAIL"
