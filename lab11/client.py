import argparse
import json
import os
from typing import Any

import requests

DEFAULT_BASE_URL = "http://127.0.0.1:5000"
PATCHABLE_FIELDS = ("full_name", "group", "course", "email")
CACHE_HEADERS = ("X-Cache", "X-Cache-Backend", "X-Cache-TTL")


class StudentApiClient:
    """HTTP-клиент REST API лабораторной работы №11."""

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
        for header in CACHE_HEADERS:
            if header in response.headers:
                print(f"{header}: {response.headers[header]}")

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
            "email": input("Email: ").strip(),
        }
        self.request("POST", "/students", json=payload)

    def update_student(self) -> None:
        student_id = prompt_int("ID студента: ")
        payload = {
            "full_name": input("Новое ФИО: ").strip(),
            "group": input("Новая группа: ").strip(),
            "course": prompt_int("Новый курс (1-6): "),
            "email": input("Новый email: ").strip(),
        }
        self.request("PUT", f"/students/{student_id}", json=payload)

    def patch_student(self) -> None:
        student_id = prompt_int("ID студента: ")
        field = input("Поле (" + ", ".join(PATCHABLE_FIELDS) + "): ").strip()
        if field not in PATCHABLE_FIELDS:
            print("[ОШИБКА] Неизвестное поле")
            return

        if field == "course":
            value: Any = prompt_int("Новое значение: ")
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
        min_grade = input("Минимальный средний балл (Enter — пропустить): ").strip()
        max_grade = input("Максимальный средний балл (Enter — пропустить): ").strip()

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

    def show_subjects(self) -> None:
        self.request("GET", "/subjects")

    def show_student_subjects(self) -> None:
        student_id = prompt_int("ID студента: ")
        self.request("GET", f"/students/{student_id}/subjects")

    def enroll_student(self) -> None:
        student_id = prompt_int("ID студента: ")
        subjects: list[dict[str, int]] = []
        print("Введите предметы и оценки. Пустой ID завершает ввод.")
        while True:
            raw_subject_id = input("ID предмета: ").strip()
            if not raw_subject_id:
                break
            try:
                subject_id = int(raw_subject_id)
            except ValueError:
                print("[ОШИБКА] ID предмета должен быть целым числом")
                continue
            grade = prompt_int("Оценка (2-5): ")
            subjects.append({"subject_id": subject_id, "grade": grade})

        if not subjects:
            print("Оценки не введены")
            return
        self.request(
            "POST",
            f"/students/{student_id}/subjects",
            json={"subjects": subjects},
        )

    def remove_subject(self) -> None:
        student_id = prompt_int("ID студента: ")
        subject_id = prompt_int("ID предмета: ")
        self.request("DELETE", f"/students/{student_id}/subjects/{subject_id}")

    def show_schedule(self) -> None:
        group = input("Группа: ").strip()
        self.request("GET", f"/schedule/{group}")

    def invalidate_schedule(self) -> None:
        group = input("Группа: ").strip()
        self.request("DELETE", f"/schedule/{group}/cache")

    def schedule_views(self) -> None:
        group = input("Группа: ").strip()
        self.request("POST", f"/schedule/{group}/views")

    def run(self) -> None:
        print(f"REST-клиент: {self.base_url}")
        while True:
            print(
                "\n==============================\n"
                "          REST CLIENT\n"
                "==============================\n"
                "1.  Получить список студентов\n"
                "2.  Получить студента\n"
                "3.  Создать студента\n"
                "4.  Изменить студента (PUT)\n"
                "5.  Частично изменить (PATCH)\n"
                "6.  Удалить студента\n"
                "7.  Фильтрация\n"
                "8.  Сортировка\n"
                "9.  Статистика успеваемости\n"
                "10. Справочник предметов\n"
                "11. Оценки студента\n"
                "12. Выставить оценки (транзакция)\n"
                "13. Удалить оценку по предмету\n"
                "14. Расписание группы (Redis-кэш)\n"
                "15. Сбросить кэш расписания\n"
                "16. Отметить просмотр расписания\n"
                "0.  Выход"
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
                elif choice == "10":
                    self.show_subjects()
                elif choice == "11":
                    self.show_student_subjects()
                elif choice == "12":
                    self.enroll_student()
                elif choice == "13":
                    self.remove_subject()
                elif choice == "14":
                    self.show_schedule()
                elif choice == "15":
                    self.invalidate_schedule()
                elif choice == "16":
                    self.schedule_views()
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Клиент REST API «Университет»")
    parser.add_argument(
        "--base-url",
        default=os.environ.get("LAB11_API_URL", DEFAULT_BASE_URL),
        help="адрес сервера, например http://127.0.0.1:5000",
    )
    args = parser.parse_args()
    StudentApiClient(args.base_url).run()


if __name__ == "__main__":
    main()
