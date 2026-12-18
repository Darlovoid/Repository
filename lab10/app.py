import logging

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from exceptions import ServiceError
from repository import StudentRepository
from routes import students_bp
from seed import sample_students
from service import StudentService


def register_error_handlers(app: Flask) -> None:
    """Единый JSON-формат ошибок для всех ответов API."""

    @app.errorhandler(ServiceError)
    def handle_service_error(error: ServiceError):
        return (
            jsonify({"error": error.message, "code": error.code}),
            error.status_code,
        )

    @app.errorhandler(404)
    def handle_not_found(error: HTTPException):
        return (
            jsonify({"error": "Ресурс не найден", "code": "NOT_FOUND"}),
            404,
        )

    @app.errorhandler(405)
    def handle_method_not_allowed(error: HTTPException):
        return (
            jsonify(
                {
                    "error": "HTTP-метод не поддерживается для данного ресурса",
                    "code": "METHOD_NOT_ALLOWED",
                }
            ),
            405,
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(error: HTTPException):
        return (
            jsonify(
                {
                    "error": error.description,
                    "code": error.name.upper().replace(" ", "_"),
                }
            ),
            error.code or 500,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception):
        app.logger.exception("Необработанная ошибка: %s", error)
        return (
            jsonify(
                {
                    "error": "Внутренняя ошибка сервера",
                    "code": "INTERNAL_SERVER_ERROR",
                }
            ),
            500,
        )


def create_app(seed: bool = True) -> Flask:
    """Создать Flask-приложение.

    Параметр seed позволяет тестам работать с пустым репозиторием,
    а демонстрационному запуску — с начальным набором студентов.
    """
    app = Flask(__name__)

    repository = StudentRepository(sample_students() if seed else None)
    service = StudentService(repository)

    app.extensions["student_repository"] = repository
    app.extensions["student_service"] = service

    app.register_blueprint(students_bp)
    register_error_handlers(app)

    return app


app = create_app()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    app.run(host="127.0.0.1", port=5000, debug=True)
