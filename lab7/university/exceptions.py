class UniversityError(Exception):
    """Базовое исключение предметной области."""


class ValidationError(UniversityError):
    """Некорректные входные данные."""


class NotFoundError(UniversityError):
    """Сущность не найдена."""


class DuplicateError(UniversityError):
    """Попытка добавить сущность с существующим идентификатором."""


class RepositoryError(UniversityError):
    """Ошибка работы хранилища."""
