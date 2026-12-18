from typing import Any

from flask import Blueprint, current_app, jsonify, request

from exceptions import ValidationError
from service import StudentService

students_bp = Blueprint("students", __name__, url_prefix="/students")


def get_service() -> StudentService:
    """Получить сервис, созданный в фабрике приложения."""
    return current_app.extensions["student_service"]


def json_body() -> dict[str, Any]:
    """Прочитать JSON-тело запроса и проверить его формат."""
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
    """GET /students — список студентов с фильтрацией и сортировкой."""
    students = get_service().list_students(
        group=request.args.get("group"),
        course=request.args.get("course"),
        min_grade=request.args.get("min_grade"),
        max_grade=request.args.get("max_grade"),
        sort_by=request.args.get("sort"),
        order=request.args.get("order"),
    )
    return jsonify([student.to_dict() for student in students]), 200


@students_bp.get("/statistics")
def students_statistics():
    """GET /students/statistics — специализированная операция варианта."""
    return jsonify(get_service().get_statistics()), 200


@students_bp.get("/<student_id>")
def get_student(student_id: str):
    """GET /students/{id} — получить одного студента."""
    student = get_service().get_student(student_id)
    return jsonify(student.to_dict()), 200


@students_bp.post("")
def create_student():
    """POST /students — создать студента."""
    student = get_service().create_student(json_body())
    return (
        jsonify(student.to_dict()),
        201,
        {"Location": f"/students/{student.id}"},
    )


@students_bp.put("/<student_id>")
def update_student(student_id: str):
    """PUT /students/{id} — полностью изменить студента."""
    student = get_service().update_student(student_id, json_body())
    return jsonify(student.to_dict()), 200


@students_bp.patch("/<student_id>")
def patch_student(student_id: str):
    """PATCH /students/{id} — частично изменить студента."""
    student = get_service().patch_student(student_id, json_body())
    return jsonify(student.to_dict()), 200


@students_bp.delete("/<student_id>")
def delete_student(student_id: str):
    """DELETE /students/{id} — удалить студента."""
    get_service().delete_student(student_id)
    return "", 204
