import argparse
import json
import os
from typing import Any

import requests

DEFAULT_BASE_URL = "http://127.0.0.1:5000"
PATCHABLE_FIELDS = ("full_name", "group", "course", "average_grade", "email")


class StudentApiClient:
    """HTTP-клиент REST API лабораторной работы №10."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL) -> None:
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})

    def request(self, method: str, path: str, **kwargs: Any) -> requests.Response | None:
        url = f"{self.base_url}{path}"
        try:
            response = self.session.request(method, url, timeout=5, **kwargs)
        except requests.ConnectionError:
            print(
                f"[ОШИБКА] Не удалось подключиться к {self.base_url}. "
                "Убедитесь, что сервер запущен: python app.py"
            )
            return None
        except requests.Timeout:
            print("[ОШИБКА] Сервер не ответил за 5 секунд")
            return None
        except requests.RequestException as error:
            print(f"[ОШИБКА] {error}")
            return None

        print(f"\nHTTP {response.status_code} {response.reason}")
        if response.status_code == 204 or not response.content:
            print("(тело ответа отсутствует)")
            return response

        try:
            payload = response.json()
        except ValueError:
            print(response.text)
        else:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        return response

    def list_students(self) -> None:
        self.request("GET", "/students")

    def get_student(self) -> None:
        student_id = prompt_int("ID студента: ")
        self.request("GET", f"/students/{student_id}")

    def create_student(self) -> None:
        payload = {
            "full_name": input("ФИО: ").strip(),
            "group": input("Группа: ").strip(),
            "course": prompt_int("Курс (1-6): "),
            "average_grade": prompt_float("Средний балл (0-5): "),
            "email": input("Email: ").strip(),
        }
        self.request("POST", "/students", json=payload)

    def update_student(self) -> None:
        student_id = prompt_int("ID студента: ")
        payload = {
            "full_name": input("Новое ФИО: ").strip(),
            "group": input("Новая группа: ").strip(),
            "course": prompt_int("Новый курс (1-6): "),
            "average_grade": prompt_float("Новый средний балл (0-5): "),
            "email": input("Новый email: ").strip(),
        }
        self.request("PUT", f"/students/{student_id}", json=payload)

    def patch_student(self) -> None:
        student_id = prompt_int("ID студента: ")
        field = input(
            "Поле (" + ", ".join(PATCHABLE_FIELDS) + "): "
        ).strip()
        if field not in PATCHABLE_FIELDS:
            print("[ОШИБКА] Неизвестное поле")
            return

        if field == "course":
            value: Any = prompt_int("Новое значение: ")
        elif field == "average_grade":
            value = prompt_float("Новое значение: ")
        else:
            value = input("Новое значение: ").strip()

        self.request("PATCH", f"/students/{student_id}", json={field: value})

    def delete_student(self) -> None:
        student_id = prompt_int("ID студента: ")
        self.request("DELETE", f"/students/{student_id}")

    def filter_students(self) -> None:
        params: dict[str, Any] = {}
        group = input("Группа (Enter — пропустить): ").strip()
        course = input("Курс (Enter — пропустить): ").strip()
        min_grade = input("Минимальный балл (Enter — пропустить): ").strip()
        max_grade = input("Максимальный балл (Enter — пропустить): ").strip()

        if group:
            params["group"] = group
        if course:
            params["course"] = course
        if min_grade:
            params["min_grade"] = min_grade
        if max_grade:
            params["max_grade"] = max_grade

        self.request("GET", "/students", params=params)

    def sort_students(self) -> None:
        sort_field = input(
            "Поле сортировки (full_name/group/course/average_grade/email): "
        ).strip()
        order = input("Порядок (asc/desc, по умолчанию asc): ").strip() or "asc"
        self.request(
            "GET",
            "/students",
            params={"sort": sort_field, "order": order},
        )

    def show_statistics(self) -> None:
        self.request("GET", "/students/statistics")

    def run(self) -> None:
        print(f"REST-клиент: {self.base_url}")
        while True:
            print(
                "\n=========================\n"
                "       REST CLIENT\n"
                "=========================\n"
                "1. Получить список\n"
                "2. Получить объект\n"
                "3. Создать\n"
                "4. Изменить (PUT)\n"
                "5. Частично изменить (PATCH)\n"
                "6. Удалить\n"
                "7. Фильтрация\n"
                "8. Сортировка\n"
                "9. Статистика успеваемости\n"
                "0. Выход"
            )
            choice = input("Выберите действие: ").strip()

            try:
                if choice == "1":
                    self.list_students()
                elif choice == "2":
                    self.get_student()
                elif choice == "3":
                    self.create_student()
                elif choice == "4":
                    self.update_student()
                elif choice == "5":
                    self.patch_student()
                elif choice == "6":
                    self.delete_student()
                elif choice == "7":
                    self.filter_students()
                elif choice == "8":
                    self.sort_students()
                elif choice == "9":
                    self.show_statistics()
                elif choice == "0":
                    print("Клиент завершил работу")
                    break
                else:
                    print("Неверный пункт меню")
            except ValueError as error:
                print(f"[ОШИБКА ВВОДА] {error}")
            except KeyboardInterrupt:
                print("\nКлиент завершил работу")
                break


def prompt_int(prompt: str) -> int:
    value = input(prompt).strip()
    try:
        return int(value)
    except ValueError as error:
        raise ValueError("ожидалось целое число") from error


def prompt_float(prompt: str) -> float:
    value = input(prompt).strip().replace(",", ".")
    try:
        return float(value)
    except ValueError as error:
        raise ValueError("ожидалось число") from error


def main() -> None:
    parser = argparse.ArgumentParser(description="Клиент REST API «Университет»")
    parser.add_argument(
        "--base-url",
        default=os.environ.get("LAB10_API_URL", DEFAULT_BASE_URL),
        help="адрес сервера, например http://127.0.0.1:5000",
    )
    args = parser.parse_args()
    StudentApiClient(args.base_url).run()


if __name__ == "__main__":
    main()
