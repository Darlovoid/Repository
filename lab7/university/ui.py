from typing import Callable

from .exceptions import UniversityError
from .reports import UniversityReportService
from .service import UniversityService


class ConsoleUI:
    """Пользовательский интерфейс. Бизнес-логика не использует input/print."""

    def __init__(
        self,
        service: UniversityService,
        report_service: UniversityReportService,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.service = service
        self.report_service = report_service
        self._input = input_fn
        self._output = output_fn

    def run(self) -> None:
        actions = {
            "1": self._show_students,
            "2": self._show_teachers,
            "3": self._show_courses,
            "4": self._add_student,
            "5": self._add_teacher,
            "6": self._create_course,
            "7": self._assign_teacher,
            "8": self._enroll_student,
            "9": self._assign_grade,
            "10": self._show_grades,
            "11": self._show_report,
        }

        while True:
            self._print_menu()
            try:
                choice = self._input("Выберите действие: ").strip()
            except (EOFError, KeyboardInterrupt):
                self._output("\nВыход из программы")
                break

            if choice == "0":
                self._output("Выход из программы")
                break

            action = actions.get(choice)
            if action is None:
                self._output("Неверный пункт меню")
                continue

            try:
                action()
            except (UniversityError, ValueError) as error:
                self._output(f"[ОШИБКА] {error}")

    def _print_menu(self) -> None:
        self._output(
            "\n================ УНИВЕРСИТЕТ ================\n"
            "1.  Показать студентов\n"
            "2.  Показать преподавателей\n"
            "3.  Показать курсы\n"
            "4.  Добавить студента\n"
            "5.  Добавить преподавателя\n"
            "6.  Создать курс\n"
            "7.  Назначить преподавателя на курс\n"
            "8.  Зачислить студента на курс\n"
            "9.  Выставить оценку\n"
            "10. Показать оценки\n"
            "11. Сформировать отчёт\n"
            "0.  Выход"
        )

    def _show_students(self) -> None:
        students = self.service.list_students()
        if not students:
            self._output("Студентов пока нет")
            return
        for student in students:
            self._output(
                f"{student.id}. {student.full_name} | {student.email} | "
                f"группа {student.group} | курсы: "
                f"{student.enrolled_course_ids or '-'}"
            )

    def _show_teachers(self) -> None:
        teachers = self.service.list_teachers()
        if not teachers:
            self._output("Преподавателей пока нет")
            return
        for teacher in teachers:
            self._output(
                f"{teacher.id}. {teacher.full_name} | {teacher.email} | "
                f"{teacher.department}, {teacher.position}"
            )

    def _show_courses(self) -> None:
        courses = self.service.list_courses()
        if not courses:
            self._output("Курсов пока нет")
            return
        for course in courses:
            self._output(
                f"{course.id}. {course.title} | {course.credits} з.е. | "
                f"преподаватель: {course.teacher_id or '-'}"
            )

    def _add_student(self) -> None:
        student = self.service.add_student(
            self._input("ФИО: "),
            self._input("Email: "),
            self._input("Группа: "),
        )
        self._output(f"Добавлен студент: {student}")

    def _add_teacher(self) -> None:
        teacher = self.service.add_teacher(
            self._input("ФИО: "),
            self._input("Email: "),
            self._input("Кафедра: "),
            self._input("Должность: "),
        )
        self._output(f"Добавлен преподаватель: {teacher}")

    def _create_course(self) -> None:
        title = self._input("Название курса: ")
        credits = int(self._input("Кредиты: "))
        raw_teacher = self._input("ID преподавателя (Enter — без преподавателя): ").strip()
        teacher_id = int(raw_teacher) if raw_teacher else None
        course = self.service.create_course(title, credits, teacher_id)
        self._output(f"Создан курс: {course}")

    def _assign_teacher(self) -> None:
        course_id = int(self._input("ID курса: "))
        teacher_id = int(self._input("ID преподавателя: "))
        course = self.service.assign_teacher(course_id, teacher_id)
        self._output(f"Преподаватель назначен: {course}")

    def _enroll_student(self) -> None:
        student_id = int(self._input("ID студента: "))
        course_id = int(self._input("ID курса: "))
        student = self.service.enroll_student(student_id, course_id)
        self._output(f"Студент зачислен: {student}")

    def _assign_grade(self) -> None:
        student_id = int(self._input("ID студента: "))
        course_id = int(self._input("ID курса: "))
        value = int(self._input("Оценка (2-5): "))
        comment = self._input("Комментарий (необязательно): ")
        grade = self.service.assign_grade(student_id, course_id, value, comment)
        self._output(f"Оценка выставлена: {grade}")

    def _show_grades(self) -> None:
        grades = self.service.list_grades()
        if not grades:
            self._output("Оценок пока нет")
            return
        for grade in grades:
            self._output(
                f"{grade.id}. студент {grade.student_id}, курс {grade.course_id}, "
                f"оценка {grade.value}, комментарий: {grade.comment or '-'}"
            )

    def _show_report(self) -> None:
        self._output("\n" + self.report_service.build_report())
