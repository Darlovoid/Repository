class ServiceError(Exception):
    """Базовое исключение приложения с HTTP-кодом и кодом ошибки."""

    status_code: int = 400
    code: str = "SERVICE_ERROR"

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code


class ValidationError(ServiceError):
    status_code = 400
    code = "VALIDATION_ERROR"


class StudentNotFoundError(ServiceError):
    status_code = 404
    code = "STUDENT_NOT_FOUND"


class GroupNotFoundError(ServiceError):
    status_code = 404
    code = "GROUP_NOT_FOUND"


class SubjectNotFoundError(ServiceError):
    status_code = 404
    code = "SUBJECT_NOT_FOUND"


class EnrollmentNotFoundError(ServiceError):
    status_code = 404
    code = "ENROLLMENT_NOT_FOUND"


class DuplicateEmailError(ServiceError):
    status_code = 409
    code = "DUPLICATE_EMAIL"
