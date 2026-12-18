import logging
import os
from pathlib import Path

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

import db
from cache import ScheduleCache, create_schedule_cache
from exceptions import ServiceError
from repository import LessonRepository, StudentRepository
from routes import meta_bp, schedule_bp, students_bp
from schedule_service import ScheduleService
from service import StudentService


def register_error_handlers(app: Flask) -> None:
    """Единый JSON-формат ошибок."""

    @app.errorhandler(ServiceError)
    def handle_service_error(error: ServiceError):
        return (
            jsonify({"error": error.message, "code": error.code}),
            error.status_code,
        )

    @app.errorhandler(404)
    def handle_not_found(error: HTTPException):
        return jsonify({"error": "Ресурс не найден", "code": "NOT_FOUND"}), 404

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


def create_app(
    db_path: str | Path | None = None,
    *,
    seed: bool = True,
    cache: ScheduleCache | None = None,
    redis_url: str | None = None,
    initialize_db: bool = True,
) -> Flask:
    """Создать Flask-приложение с SQLite-репозиториями и кэшем расписания."""
    app = Flask(__name__)

    database_path = Path(db_path) if db_path is not None else db.DEFAULT_DB_PATH
    if initialize_db:
        db.init_db(database_path, seed=seed)

    if cache is None:
        cache = create_schedule_cache(
            redis_url or os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")
        )

    student_repository = StudentRepository(database_path)
    lesson_repository = LessonRepository(database_path)

    app.extensions["student_repository"] = student_repository
    app.extensions["lesson_repository"] = lesson_repository
    app.extensions["student_service"] = StudentService(student_repository)
    app.extensions["schedule_service"] = ScheduleService(
        lesson_repository,
        cache,
        ttl=int(os.environ.get("SCHEDULE_CACHE_TTL", "60")),
    )
    app.config["DB_PATH"] = str(database_path)
    app.config["CDN_BASE_URL"] = os.environ.get(
        "CDN_BASE_URL", "http://127.0.0.1:5001"
    )

    app.register_blueprint(students_bp)
    app.register_blueprint(schedule_bp)
    app.register_blueprint(meta_bp)
    register_error_handlers(app)

    @app.after_request
    def add_cors_headers(response):
        # Статический JS может быть загружен с локального CDN-сервера.
        response.headers["Access-Control-Allow-Origin"] = "*"
        return response

    return app


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    application = create_app()
    application.run(host="127.0.0.1", port=5000, debug=True)
