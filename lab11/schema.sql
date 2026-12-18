PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS faculties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    dean TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    faculty_id INTEGER NOT NULL,
    FOREIGN KEY (faculty_id) REFERENCES faculties(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    course INTEGER NOT NULL CHECK (course BETWEEN 1 AND 6),
    group_id INTEGER NOT NULL,
    FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    credits INTEGER NOT NULL CHECK (credits > 0)
);

CREATE TABLE IF NOT EXISTS student_subjects (
    student_id INTEGER NOT NULL,
    subject_id INTEGER NOT NULL,
    grade INTEGER NOT NULL CHECK (grade BETWEEN 2 AND 5),
    PRIMARY KEY (student_id, subject_id),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS lessons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER NOT NULL,
    subject_id INTEGER NOT NULL,
    weekday TEXT NOT NULL,
    start_time TEXT NOT NULL,
    room TEXT NOT NULL,
    teacher TEXT NOT NULL,
    UNIQUE (group_id, weekday, start_time),
    FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE RESTRICT
);

-- Индекс для фильтрации студентов по группе.
CREATE INDEX IF NOT EXISTS idx_students_group ON students(group_id);

-- Индекс для поиска и сортировки по ФИО.
CREATE INDEX IF NOT EXISTS idx_students_name ON students(full_name);

-- Индекс для подсчёта оценок по предмету и JOIN по student_subjects.
CREATE INDEX IF NOT EXISTS idx_enrollments_subject ON student_subjects(subject_id);

-- Индекс для выборки расписания группы.
CREATE INDEX IF NOT EXISTS idx_lessons_group_day ON lessons(group_id, weekday);
