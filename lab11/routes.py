from typing import Any

from flask import Blueprint, current_app, jsonify, request

from exceptions import ValidationError
from schedule_service import ScheduleService
from service import StudentService

students_bp = Blueprint("students", __name__, url_prefix="/students")
schedule_bp = Blueprint("schedule", __name__, url_prefix="/schedule")
meta_bp = Blueprint("meta", __name__)


def student_service() -> StudentService:
    return current_app.extensions["student_service"]


def schedule_service() -> ScheduleService:
    return current_app.extensions["schedule_service"]


def json_body() -> dict[str, Any]:
    if not request.is_json:
        raise ValidationError(
            "Ожидается Content-Type: application/json",
            code="INVALID_CONTENT_TYPE",
        )
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError(
            "Тело запроса должно быть JSON-объектом",
            code="INVALID_JSON",
        )
    return data


@students_bp.get("")
def list_students():
    """Список студентов с фильтрацией и сортировкой."""
    students = student_service().list_students(
        group=request.args.get("group"),
        course=request.args.get("course"),
        min_grade=request.args.get("min_grade"),
        max_grade=request.args.get("max_grade"),
        sort_by=request.args.get("sort"),
        order=request.args.get("order"),
    )
    return jsonify([student.to_dict() for student in students]), 200


@students_bp.get("/statistics")
def statistics():
    """Специализированная SQL-операция: статистика успеваемости."""
    return jsonify(student_service().get_statistics()), 200


@students_bp.get("/<student_id>")
def get_student(student_id: str):
    student = student_service().get_student(student_id)
    return jsonify(student.to_dict()), 200


@students_bp.post("")
def create_student():
    student = student_service().create_student(json_body())
    return (
        jsonify(student.to_dict()),
        201,
        {"Location": f"/students/{student.id}"},
    )


@students_bp.put("/<student_id>")
def update_student(student_id: str):
    student = student_service().update_student(student_id, json_body())
    return jsonify(student.to_dict()), 200


@students_bp.patch("/<student_id>")
def patch_student(student_id: str):
    student = student_service().patch_student(student_id, json_body())
    return jsonify(student.to_dict()), 200


@students_bp.delete("/<student_id>")
def delete_student(student_id: str):
    student_service().delete_student(student_id)
    return "", 204


@students_bp.get("/<student_id>/subjects")
def get_student_subjects(student_id: str):
    enrollments = student_service().get_student_subjects(student_id)
    return jsonify([item.to_dict() for item in enrollments]), 200


@students_bp.post("/<student_id>/subjects")
def enroll_student(student_id: str):
    """Выставить оценки. Все вставки выполняются одной транзакцией."""
    service = student_service()
    enrollments = service.enroll_student(student_id, json_body())
    return (
        jsonify(
            {
                "student_id": int(student_id),
                "subjects": [item.to_dict() for item in enrollments],
            }
        ),
        201,
    )


@students_bp.delete("/<student_id>/subjects/<subject_id>")
def remove_student_subject(student_id: str, subject_id: str):
    student_service().remove_subject(student_id, subject_id)
    return "", 204


@meta_bp.get("/subjects")
def list_subjects():
    subjects = student_service().get_all_subjects()
    return jsonify([subject.to_dict() for subject in subjects]), 200


@meta_bp.get("/health")
def health():
    return (
        jsonify(
            {
                "status": "ok",
                "database": "SQLite",
                "cache_backend": schedule_service().backend,
            }
        ),
        200,
    )


@schedule_bp.get("/<group>")
def get_schedule(group: str):
    lessons, cache_state = schedule_service().get_schedule(group)
    response = jsonify([lesson.to_dict() for lesson in lessons])
    response.headers["X-Cache"] = cache_state
    response.headers["X-Cache-Backend"] = schedule_service().backend
    response.headers["X-Cache-TTL"] = str(schedule_service().ttl)
    response.headers["Cache-Control"] = "no-store"
    return response, 200


@schedule_bp.delete("/<group>/cache")
def invalidate_schedule(group: str):
    schedule_service().invalidate(group)
    response = current_app.response_class(status=204)
    response.headers["X-Cache-Backend"] = schedule_service().backend
    return response


@schedule_bp.get("/<group>/views")
def get_schedule_views(group: str):
    return (
        jsonify(
            {
                "group": group,
                "views": schedule_service().get_views(group),
                "cache_backend": schedule_service().backend,
            }
        ),
        200,
    )


@schedule_bp.post("/<group>/views")
def register_schedule_view(group: str):
    return (
        jsonify(
            {
                "group": group,
                "views": schedule_service().register_view(group),
                "cache_backend": schedule_service().backend,
            }
        ),
        200,
    )
