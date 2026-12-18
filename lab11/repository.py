import sqlite3
from contextlib import closing
from pathlib import Path

import db
from models import Enrollment, Lesson, Student, Subject

STUDENT_SELECT = """
SELECT
    s.id,
    s.full_name,
    g.name AS group_name,
    s.course,
    s.email,
    COALESCE(ROUND(AVG(ss.grade), 2), 0.0) AS average_grade
FROM students AS s
JOIN groups AS g ON g.id = s.group_id
LEFT JOIN student_subjects AS ss ON ss.student_id = s.id
"""

STUDENT_GROUP_BY = """
GROUP BY s.id, s.full_name, g.name, s.course, s.email
"""

ORDER_BY_FIELDS = {
    "full_name": "s.full_name COLLATE NOCASE",
    "group": "g.name COLLATE NOCASE",
    "course": "s.course",
    "average_grade": "average_grade",
    "email": "s.email COLLATE NOCASE",
}


def _row_to_student(row: sqlite3.Row) -> Student:
    return Student(
        id=row["id"],
        full_name=row["full_name"],
        group=row["group_name"],
        course=row["course"],
        average_grade=float(row["average_grade"]),
        email=row["email"],
    )


class StudentRepository:
    """Repository студентов: все операции выполняются через SQL."""

    def __init__(self, db_path: str | Path = db.DEFAULT_DB_PATH) -> None:
        self.db_path = str(db_path)

    def _connect(self) -> sqlite3.Connection:
        return db.connect(self.db_path)

    def get_all(
        self,
        *,
        group: str | None = None,
        course: int | None = None,
        min_grade: float | None = None,
        max_grade: float | None = None,
        sort_by: str | None = None,
        order: str = "asc",
    ) -> list[Student]:
        where: list[str] = []
        params: list[object] = []
        having: list[str] = []
        having_params: list[object] = []

        if group is not None:
            canonical_group = self.get_group_name(group)
            if canonical_group is None:
                return []
            where.append("g.name = ?")
            params.append(canonical_group)
        if course is not None:
            where.append("s.course = ?")
            params.append(course)
        if min_grade is not None:
            having.append("COALESCE(AVG(ss.grade), 0.0) >= ?")
            having_params.append(min_grade)
        if max_grade is not None:
            having.append("COALESCE(AVG(ss.grade), 0.0) <= ?")
            having_params.append(max_grade)

        query = STUDENT_SELECT
        if where:
            query += " WHERE " + " AND ".join(where)
        query += STUDENT_GROUP_BY
        if having:
            query += " HAVING " + " AND ".join(having)

        if sort_by is not None:
            direction = "DESC" if order == "desc" else "ASC"
            query += f" ORDER BY {ORDER_BY_FIELDS[sort_by]} {direction}, s.id ASC"
        else:
            query += " ORDER BY s.id ASC"

        with closing(self._connect()) as connection:
            rows = connection.execute(
                query,
                tuple(params + having_params),
            ).fetchall()
        return [_row_to_student(row) for row in rows]

    def get_by_id(self, student_id: int) -> Student | None:
        query = (
            STUDENT_SELECT
            + " WHERE s.id = ?"
            + STUDENT_GROUP_BY
        )
        with closing(self._connect()) as connection:
            row = connection.execute(query, (student_id,)).fetchone()
        return _row_to_student(row) if row is not None else None

    def create(self, student: Student, group_id: int) -> Student:
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                """
                INSERT INTO students (full_name, email, course, group_id)
                VALUES (?, ?, ?, ?)
                """,
                (student.full_name, student.email, student.course, group_id),
            )
            connection.commit()
            student_id = int(cursor.lastrowid)

        created = self.get_by_id(student_id)
        if created is None:  # pragma: no cover - защита от рассогласования
            raise RuntimeError("Не удалось прочитать созданного студента")
        return created

    def update(self, student: Student, group_id: int) -> Student | None:
        with closing(self._connect()) as connection:
            connection.execute(
                """
                UPDATE students
                SET full_name = ?, email = ?, course = ?, group_id = ?
                WHERE id = ?
                """,
                (
                    student.full_name,
                    student.email,
                    student.course,
                    group_id,
                    student.id,
                ),
            )
            connection.commit()
        return self.get_by_id(student.id)

    def delete(self, student_id: int) -> bool:
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                "DELETE FROM students WHERE id = ?",
                (student_id,),
            )
            connection.commit()
            return cursor.rowcount > 0

    def email_exists(self, email: str, exclude_id: int | None = None) -> bool:
        query = "SELECT 1 FROM students WHERE email = ? COLLATE NOCASE"
        params: list[object] = [email]
        if exclude_id is not None:
            query += " AND id != ?"
            params.append(exclude_id)
        with closing(self._connect()) as connection:
            return connection.execute(query, tuple(params)).fetchone() is not None

    def get_group_name(self, group_name: str) -> str | None:
        """Найти каноническое название группы без учёта регистра.

        SQLite без ICU некорректно сравнивает кириллицу через COLLATE NOCASE,
        поэтому сравнение выполняется в Python через casefold().
        """
        target = group_name.strip().casefold()
        with closing(self._connect()) as connection:
            rows = connection.execute("SELECT name FROM groups").fetchall()
        for row in rows:
            if row["name"].casefold() == target:
                return str(row["name"])
        return None

    def get_group_id(self, group_name: str) -> int | None:
        canonical_name = self.get_group_name(group_name)
        if canonical_name is None:
            return None
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT id FROM groups WHERE name = ?",
                (canonical_name,),
            ).fetchone()
        return int(row["id"]) if row is not None else None

    def get_all_subjects(self) -> list[Subject]:
        with closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT id, name, credits FROM subjects ORDER BY name"
            ).fetchall()
        return [
            Subject(
                id=row["id"],
                name=row["name"],
                credits=row["credits"],
            )
            for row in rows
        ]

    def get_enrollments(self, student_id: int) -> list[Enrollment]:
        with closing(self._connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    ss.subject_id,
                    sub.name AS subject_name,
                    ss.grade,
                    sub.credits
                FROM student_subjects AS ss
                JOIN subjects AS sub ON sub.id = ss.subject_id
                WHERE ss.student_id = ?
                ORDER BY sub.name
                """,
                (student_id,),
            ).fetchall()
        return [
            Enrollment(
                subject_id=row["subject_id"],
                subject_name=row["subject_name"],
                grade=row["grade"],
                credits=row["credits"],
            )
            for row in rows
        ]

    def get_subject_ids(self, subject_ids: list[int]) -> set[int]:
        if not subject_ids:
            return set()
        placeholders = ", ".join("?" for _ in subject_ids)
        query = f"SELECT id FROM subjects WHERE id IN ({placeholders})"
        with closing(self._connect()) as connection:
            rows = connection.execute(query, tuple(subject_ids)).fetchall()
        return {int(row["id"]) for row in rows}

    def upsert_enrollments(
        self,
        student_id: int,
        items: list[tuple[int, int]],
    ) -> None:
        """Записать несколько оценок одной транзакцией.

        Если хотя бы одна вставка завершится ошибкой, будут отменены все
        изменения — это демонстрация требования ACID/Atomicity.
        """
        connection = self._connect()
        try:
            connection.execute("BEGIN")
            for subject_id, grade in items:
                connection.execute(
                    """
                    INSERT INTO student_subjects (student_id, subject_id, grade)
                    VALUES (?, ?, ?)
                    ON CONFLICT(student_id, subject_id)
                    DO UPDATE SET grade = excluded.grade
                    """,
                    (student_id, subject_id, grade),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def delete_enrollment(self, student_id: int, subject_id: int) -> bool:
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                """
                DELETE FROM student_subjects
                WHERE student_id = ? AND subject_id = ?
                """,
                (student_id, subject_id),
            )
            connection.commit()
            return cursor.rowcount > 0

    def get_statistics(self) -> dict[str, object]:
        with closing(self._connect()) as connection:
            row = connection.execute(
                """
                WITH student_avg AS (
                    SELECT
                        s.id,
                        COALESCE(AVG(ss.grade), 0.0) AS avg_grade
                    FROM students AS s
                    LEFT JOIN student_subjects AS ss
                        ON ss.student_id = s.id
                    GROUP BY s.id
                )
                SELECT
                    COUNT(*) AS students_count,
                    COALESCE(ROUND(AVG(sa.avg_grade), 2), 0.0) AS average_grade,
                    ROUND(MIN(sa.avg_grade), 2) AS min_grade,
                    ROUND(MAX(sa.avg_grade), 2) AS max_grade,
                    COALESCE(SUM(
                        CASE WHEN sa.avg_grade >= 4.5 THEN 1 ELSE 0 END
                    ), 0) AS excellent_students,
                    (SELECT COUNT(DISTINCT group_id) FROM students) AS groups_count
                FROM student_avg AS sa
                """
            ).fetchone()

        return {
            "students_count": row["students_count"],
            "average_grade": row["average_grade"],
            "min_grade": row["min_grade"],
            "max_grade": row["max_grade"],
            "excellent_students": row["excellent_students"],
            "groups_count": row["groups_count"],
        }


class LessonRepository:
    """Repository расписания — данные читаются из таблицы lessons."""

    def __init__(self, db_path: str | Path = db.DEFAULT_DB_PATH) -> None:
        self.db_path = str(db_path)

    def get_group_name(self, group_name: str) -> str | None:
        target = group_name.strip().casefold()
        with closing(db.connect(self.db_path)) as connection:
            rows = connection.execute("SELECT name FROM groups").fetchall()
        for row in rows:
            if row["name"].casefold() == target:
                return str(row["name"])
        return None

    def group_exists(self, group_name: str) -> bool:
        return self.get_group_name(group_name) is not None

    def get_by_group(self, group_name: str) -> list[Lesson]:
        canonical_name = self.get_group_name(group_name)
        if canonical_name is None:
            return []
        with closing(db.connect(self.db_path)) as connection:
            rows = connection.execute(
                """
                SELECT
                    l.id,
                    l.weekday,
                    l.start_time,
                    l.room,
                    l.teacher,
                    sub.name AS subject
                FROM lessons AS l
                JOIN groups AS g ON g.id = l.group_id
                JOIN subjects AS sub ON sub.id = l.subject_id
                WHERE g.name = ? COLLATE NOCASE
                ORDER BY
                    CASE l.weekday
                        WHEN 'Понедельник' THEN 1
                        WHEN 'Вторник' THEN 2
                        WHEN 'Среда' THEN 3
                        WHEN 'Четверг' THEN 4
                        WHEN 'Пятница' THEN 5
                        WHEN 'Суббота' THEN 6
                        ELSE 7
                    END,
                    l.start_time
                """,
                (canonical_name,),
            ).fetchall()

        return [
            Lesson(
                id=row["id"],
                weekday=row["weekday"],
                start_time=row["start_time"],
                room=row["room"],
                teacher=row["teacher"],
                subject=row["subject"],
            )
            for row in rows
        ]
