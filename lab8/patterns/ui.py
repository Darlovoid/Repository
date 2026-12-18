from typing import Callable

from .exceptions import UniversityError
from .observers import (
    GradeLoggerObserver,
    StatisticsObserver,
    StudentNotificationObserver,
)
from .service import UniversityService
from .strategies import GradingStrategyFactory


class ConsoleUI:
    """Консольный интерфейс приложения."""

    def __init__(
        self,
        service: UniversityService,
        notifications: StudentNotificationObserver,
        grade_logger: GradeLoggerObserver,
        statistics: StatisticsObserver,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.service = service
        self.notifications = notifications
        self.grade_logger = grade_logger
        self.statistics = statistics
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
            "10": self._update_grade,
            "11": self._switch_strategy,
            "12": self._show_grades,
            "13": self._show_notifications,
            "14": self._show_log,
            "15": self._show_statistics,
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
            "\n============ УНИВЕРСИТЕТ: ПАТТЕРНЫ ============\n"
            f"Текущая стратегия: {self.service.strategy.title}\n"
            "1.  Показать студентов\n"
            "2.  Показать преподавателей\n"
            "3.  Показать курсы\n"
            "4.  Добавить студента (UserFactory)\n"
            "5.  Добавить преподавателя (UserFactory)\n"
            "6.  Создать курс\n"
            "7.  Назначить преподавателя\n"
            "8.  Зачислить студента\n"
            "9.  Выставить оценку\n"
            "10. Изменить оценку\n"
            "11. Переключить стратегию оценивания\n"
            "12. Показать оценки\n"
            "13. Уведомления студентам\n"
            "14. Журнал изменений оценок\n"
            "15. Статистика\n"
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
                f"группа {student.group} | курсы: {student.course_ids or '-'}"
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
        student = self.service.register_student(
            self._input("ФИО: "),
            self._input("Email: "),
            self._input("Группа: "),
        )
        self._output(f"Создан студент через UserFactory: {student}")

    def _add_teacher(self) -> None:
        teacher = self.service.register_teacher(
            self._input("ФИО: "),
            self._input("Email: "),
            self._input("Кафедра: "),
            self._input("Должность: "),
        )
        self._output(f"Создан преподаватель через UserFactory: {teacher}")

    def _create_course(self) -> None:
        title = self._input("Название курса: ")
        credits = int(self._input("Кредиты: "))
        raw_teacher = self._input("ID преподавателя (Enter — пропустить): ").strip()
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
        grade = self.service.assign_grade(student_id, course_id, value)
        self._output(
            f"Оценка #{grade.id}: {grade.result_text} "
            f"(режим: {grade.mode.value}, зачтено: {grade.passed})"
        )

    def _update_grade(self) -> None:
        grade_id = int(self._input("ID оценки: "))
        new_value = int(self._input("Новая оценка (2-5): "))
        grade = self.service.update_grade(grade_id, new_value)
        self._output(
            f"Оценка #{grade.id} изменена: {grade.result_text} "
            f"(режим: {grade.mode.value})"
        )

    def _switch_strategy(self) -> None:
        self._output("1 — standard, 2 — rating, 3 — pass_fail")
        choice = self._input("Новая стратегия: ").strip()
        modes = {"1": "standard", "2": "rating", "3": "pass_fail"}
        if choice not in modes:
            self._output("Неверный выбор")
            return
        strategy = GradingStrategyFactory.create(modes[choice])
        self.service.set_strategy(strategy)
        self._output(f"Стратегия переключена: {strategy.title}")

    def _show_grades(self) -> None:
        grades = self.service.list_grades()
        if not grades:
            self._output("Оценок пока нет")
            return
        for grade in grades:
            self._output(
                f"{grade.id}. студент {grade.student_id}, курс {grade.course_id}, "
                f"оценка {grade.value}, режим {grade.mode.value}, "
                f"результат: {grade.result_text}, зачтено: {grade.passed}"
            )

    def _show_notifications(self) -> None:
        if not self.notifications.notifications:
            self._output("Уведомлений пока нет")
            return
        for index, item in enumerate(self.notifications.notifications, start=1):
            self._output(f"{index}. {item['recipient']}: {item['message']}")

    def _show_log(self) -> None:
        if not self.grade_logger.records:
            self._output("Журнал пуст")
            return
        for record in self.grade_logger.records:
            self._output(str(record))

    def _show_statistics(self) -> None:
        self._output(str(self.statistics.get_statistics()))
