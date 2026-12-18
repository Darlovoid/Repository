VALID_STUDENT = {
    "full_name": "Новиков Илья Андреевич",
    "group": "ИВТ-21",
    "course": 1,
    "email": "i.novikov@university.ru",
}


def test_get_students(client):
    response = client.get("/students")

    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 10
    assert data[0]["average_grade"] == 4.67


def test_get_student(client):
    response = client.get("/students/1")

    assert response.status_code == 200
    assert response.get_json()["full_name"] == "Иванов Алексей Сергеевич"


def test_get_missing_student_returns_404(client):
    response = client.get("/students/999")

    assert response.status_code == 404
    assert response.get_json()["code"] == "STUDENT_NOT_FOUND"


def test_invalid_student_id_returns_400(client):
    response = client.get("/students/abc")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_ID"


def test_create_student(client):
    response = client.post("/students", json=VALID_STUDENT)

    assert response.status_code == 201
    assert response.headers["Location"] == "/students/11"
    assert response.get_json()["id"] == 11
    assert response.get_json()["average_grade"] == 0.0


def test_create_student_validation_error(client):
    response = client.post(
        "/students",
        json={**VALID_STUDENT, "course": 0},
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_COURSE"


def test_create_student_with_unknown_group(client):
    response = client.post(
        "/students",
        json={**VALID_STUDENT, "group": "НЕТ-1"},
    )

    assert response.status_code == 404
    assert response.get_json()["code"] == "GROUP_NOT_FOUND"


def test_put_student(client):
    payload = {
        "full_name": "Иванов Алексей Сергеевич",
        "group": "ПИ-22",
        "course": 3,
        "email": "a.ivanov@university.ru",
    }

    response = client.put("/students/1", json=payload)

    assert response.status_code == 200
    assert response.get_json()["group"] == "ПИ-22"
    assert response.get_json()["course"] == 3


def test_patch_student(client):
    response = client.patch("/students/1", json={"course": 3})

    assert response.status_code == 200
    assert response.get_json()["course"] == 3
    assert response.get_json()["full_name"] == "Иванов Алексей Сергеевич"


def test_delete_student(client):
    response = client.delete("/students/10")

    assert response.status_code == 204
    assert response.data == b""
    assert client.get("/students/10").status_code == 404


def test_filter_students(client):
    response = client.get("/students", query_string={"group": "ИВТ-21"})

    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 4
    assert all(student["group"] == "ИВТ-21" for student in data)


def test_filter_by_grade_range(client):
    response = client.get(
        "/students",
        query_string={"min_grade": 4.5, "sort": "average_grade", "order": "desc"},
    )

    assert response.status_code == 200
    grades = [student["average_grade"] for student in response.get_json()]
    assert grades == [5.0, 4.67, 4.67]


def test_sort_students(client):
    response = client.get(
        "/students",
        query_string={"sort": "average_grade", "order": "desc"},
    )

    assert response.status_code == 200
    grades = [student["average_grade"] for student in response.get_json()]
    assert grades == [5.0, 4.67, 4.67, 4.33, 4.33, 4.33, 4.33, 3.33, 3.33, 2.67]


def test_statistics_endpoint(client):
    response = client.get("/students/statistics")

    assert response.status_code == 200
    assert response.get_json() == {
        "students_count": 10,
        "average_grade": 4.1,
        "min_grade": 2.67,
        "max_grade": 5.0,
        "excellent_students": 3,
        "groups_count": 3,
    }


def test_subjects_catalog(client):
    response = client.get("/subjects")

    assert response.status_code == 200
    assert len(response.get_json()) == 5


def test_student_subjects(client):
    response = client.get("/students/1/subjects")

    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 3
    assert {item["subject_name"] for item in data} == {
        "Математический анализ",
        "Программирование",
        "Базы данных",
    }


def test_enroll_student_transaction(client):
    response = client.post(
        "/students/1/subjects",
        json={"subjects": [{"subject_id": 5, "grade": 5}]},
    )

    assert response.status_code == 201
    data = response.get_json()
    assert data["student_id"] == 1
    grades = {item["subject_id"]: item["grade"] for item in data["subjects"]}
    assert grades[5] == 5

    updated = client.get("/students/1").get_json()
    assert updated["average_grade"] == 4.75


def test_enroll_student_with_invalid_subject_is_rolled_back(client):
    before = client.get("/students/1/subjects").get_json()

    response = client.post(
        "/students/1/subjects",
        json={
            "subjects": [
                {"subject_id": 5, "grade": 5},
                {"subject_id": 999, "grade": 4},
            ]
        },
    )

    assert response.status_code == 404
    assert response.get_json()["code"] == "SUBJECT_NOT_FOUND"
    assert client.get("/students/1/subjects").get_json() == before


def test_remove_student_subject(client):
    response = client.delete("/students/1/subjects/3")

    assert response.status_code == 204
    subjects = client.get("/students/1/subjects").get_json()
    assert 3 not in {item["subject_id"] for item in subjects}

    missing = client.delete("/students/1/subjects/3")
    assert missing.status_code == 404
    assert missing.get_json()["code"] == "ENROLLMENT_NOT_FOUND"


def test_schedule_cache_miss_then_hit(client):
    first = client.get("/schedule/ИВТ-21")
    second = client.get("/schedule/ИВТ-21")

    assert first.status_code == 200
    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "HIT"
    assert len(first.get_json()) == 2
    assert first.get_json() == second.get_json()


def test_schedule_cache_invalidation(client):
    assert client.get("/schedule/ИВТ-21").headers["X-Cache"] == "MISS"
    assert client.get("/schedule/ИВТ-21").headers["X-Cache"] == "HIT"

    invalidated = client.delete("/schedule/ИВТ-21/cache")
    assert invalidated.status_code == 204

    assert client.get("/schedule/ИВТ-21").headers["X-Cache"] == "MISS"


def test_schedule_views_counter(client):
    assert client.get("/schedule/ИВТ-21/views").get_json()["views"] == 0

    first = client.post("/schedule/ИВТ-21/views")
    second = client.post("/schedule/ИВТ-21/views")

    assert first.get_json()["views"] == 1
    assert second.get_json()["views"] == 2
    assert client.get("/schedule/ИВТ-21/views").get_json()["views"] == 2


def test_schedule_unknown_group(client):
    response = client.get("/schedule/НЕТ-1")

    assert response.status_code == 404
    assert response.get_json()["code"] == "GROUP_NOT_FOUND"


def test_method_not_allowed_returns_json_405(client):
    response = client.post("/students/1", json={})

    assert response.status_code == 405
    assert response.get_json()["code"] == "METHOD_NOT_ALLOWED"


def test_malformed_json_returns_400(client):
    response = client.post(
        "/students",
        data="{not valid json",
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_JSON"


def test_duplicate_email_returns_409(client):
    response = client.post(
        "/students",
        json={**VALID_STUDENT, "email": "A.IVANOV@UNIVERSITY.RU"},
    )

    assert response.status_code == 409
    assert response.get_json()["code"] == "DUPLICATE_EMAIL"


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json()["database"] == "SQLite"
    assert response.get_json()["cache_backend"] == "memory"
