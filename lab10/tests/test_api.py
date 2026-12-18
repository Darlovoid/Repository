VALID_STUDENT = {
    "full_name": "Новиков Илья Андреевич",
    "group": "ИВТ-23",
    "course": 1,
    "average_grade": 4.2,
    "email": "i.novikov@university.ru",
}


def test_get_students(client):
    response = client.get("/students")

    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 6
    assert data[0]["full_name"] == "Иванов Алексей Сергеевич"


def test_get_student(client):
    response = client.get("/students/1")

    assert response.status_code == 200
    assert response.get_json()["email"] == "a.ivanov@university.ru"


def test_get_missing_student_returns_404(client):
    response = client.get("/students/999")

    assert response.status_code == 404
    assert response.get_json() == {
        "error": "Студент с ID 999 не найден",
        "code": "STUDENT_NOT_FOUND",
    }


def test_invalid_student_id_returns_400(client):
    response = client.get("/students/abc")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_ID"


def test_create_student(client):
    response = client.post("/students", json=VALID_STUDENT)

    assert response.status_code == 201
    assert response.headers["Location"] == "/students/7"
    assert response.get_json()["id"] == 7

    created = client.get("/students/7")
    assert created.status_code == 200
    assert created.get_json()["full_name"] == VALID_STUDENT["full_name"]


def test_create_student_validation_error(client):
    response = client.post(
        "/students",
        json={**VALID_STUDENT, "average_grade": -1},
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_GRADE"


def test_put_student(client):
    payload = {
        "full_name": "Иванов Алексей Сергеевич",
        "group": "ИВТ-21",
        "course": 3,
        "average_grade": 4.6,
        "email": "a.ivanov@university.ru",
    }

    response = client.put("/students/1", json=payload)

    assert response.status_code == 200
    assert response.get_json()["course"] == 3
    assert response.get_json()["average_grade"] == 4.6


def test_patch_student(client):
    response = client.patch("/students/1", json={"average_grade": 4.1})

    assert response.status_code == 200
    assert response.get_json()["average_grade"] == 4.1
    assert response.get_json()["full_name"] == "Иванов Алексей Сергеевич"


def test_delete_student(client):
    response = client.delete("/students/1")

    assert response.status_code == 204
    assert response.data == b""

    assert client.get("/students/1").status_code == 404


def test_filter_students(client):
    response = client.get("/students", query_string={"group": "ИВТ-21"})

    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 2
    assert all(student["group"] == "ИВТ-21" for student in data)


def test_filter_by_grade_range(client):
    response = client.get(
        "/students",
        query_string={"min_grade": 4.0, "max_grade": 4.8},
    )

    assert response.status_code == 200
    grades = [student["average_grade"] for student in response.get_json()]
    assert grades == [4.8, 4.4]


def test_sort_students(client):
    response = client.get(
        "/students",
        query_string={"sort": "average_grade", "order": "desc"},
    )

    assert response.status_code == 200
    grades = [student["average_grade"] for student in response.get_json()]
    assert grades == [5.0, 4.9, 4.8, 4.4, 3.6, 2.9]


def test_statistics_endpoint(client):
    response = client.get("/students/statistics")

    assert response.status_code == 200
    assert response.get_json() == {
        "students_count": 6,
        "average_grade": 4.27,
        "min_grade": 2.9,
        "max_grade": 5.0,
        "excellent_students": 3,
        "groups_count": 3,
    }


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
    payload = {
        "full_name": "Другой Студент",
        "group": "ИВТ-21",
        "course": 2,
        "average_grade": 4.0,
        "email": "A.IVANOV@UNIVERSITY.RU",
    }

    response = client.post("/students", json=payload)

    assert response.status_code == 409
    assert response.get_json()["code"] == "DUPLICATE_EMAIL"
