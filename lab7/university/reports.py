import json
from typing import Any, Sequence

from .interfaces import ReadableRepository, ReportFormatter
from .models import Course, Grade, Student, Teacher


class TextReportFormatter:
    """Форматирует отчёт в текстовую таблицу."""

    def format(
        self,
        title: str,
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
    ) -> str:
        columns = len(headers)
        widths = []
        for index in range(columns):
            values = [str(headers[index])]
            values.extend(str(row[index]) for row in rows)
            widths.append(max(len(value) for value in values))

        def make_row(values: Sequence[str]) -> str:
            cells = [str(value).ljust(widths[i]) for i, value in enumerate(values)]
            return " | ".join(cells)

        separator = "-+-".join("-" * width for width in widths)
        lines = [title, "=" * len(title), make_row(headers), separator]
        lines.extend(make_row(row) for row in rows)
        return "\n".join(lines)


class JsonReportFormatter:
    """Форматирует отчёт в JSON."""

    def format(
        self,
        title: str,
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
    ) -> str:
        payload: dict[str, Any] = {
            "title": title,
            "rows": [
                {str(headers[i]): str(row[i]) for i in range(len(headers))}
                for row in rows
            ],
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)


class UniversityReportService:
    """Формирует отчёт, используя только интерфейсы чтения (ISP)."""

    def __init__(
        self,
        students: ReadableRepository[Student],
        teachers: ReadableRepository[Teacher],
        courses: ReadableRepository[Course],
        grades: ReadableRepository[Grade],
        formatter: ReportFormatter,
    ) -> None:
        self.students = students
        self.teachers = teachers
        self.courses = courses
        self.grades = grades
        self.formatter = formatter

    def build_report(self) -> str:
        courses_by_id = {course.id: course for course in self.courses.get_all()}
        teachers_by_id = {teacher.id: teacher for teacher in self.teachers.get_all()}
        grades = self.grades.get_all()

        rows: list[list[str]] = []
        for student in sorted(self.students.get_all(), key=lambda item: item.id):
            student_grades = [grade for grade in grades if grade.student_id == student.id]
            values = [grade.value for grade in student_grades]
            average = f"{sum(values) / len(values):.2f}" if values else "-"

            course_titles = [
                courses_by_id[course_id].title
                for course_id in student.enrolled_course_ids
                if course_id in courses_by_id
            ]
            teacher_names = sorted(
                {
                    teachers_by_id[courses_by_id[course_id].teacher_id].full_name
                    for course_id in student.enrolled_course_ids
                    if course_id in courses_by_id
                    and courses_by_id[course_id].teacher_id in teachers_by_id
                }
            )
            rows.append(
                [
                    str(student.id),
                    student.full_name,
                    student.group,
                    ", ".join(course_titles) or "-",
                    ", ".join(teacher_names) or "-",
                    ", ".join(str(value) for value in values) or "-",
                    average,
                ]
            )

        return self.formatter.format(
            "Отчёт по университету",
            [
                "ID",
                "Студент",
                "Группа",
                "Курсы",
                "Преподаватели",
                "Оценки",
                "Средний балл",
            ],
            rows,
        )
