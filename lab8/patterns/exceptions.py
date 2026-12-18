class UniversityError(Exception):
    """Базовое исключение приложения."""


class ValidationError(UniversityError):
    """Некорректные входные данные."""


class NotFoundError(UniversityError):
    """Сущность не найдена."""


class RepositoryError(UniversityError):
    """Ошибка репозитория."""
