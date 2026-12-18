-- =====================================================================
-- Лабораторная работа №11. Вариант 1 «Университет»
-- 18 SQL-запросов к базе данных.
-- Запросы 1–9, 13–17 только читают данные.
-- Запросы 10–12 и 18 выполняются внутри транзакции с ROLLBACK,
-- поэтому запуск файла не изменяет демонстрационную базу.
-- =====================================================================

-- 1. SELECT: все студенты.
SELECT id, full_name, email, course, group_id
FROM students;

-- 2. WHERE: студенты третьего курса.
SELECT id, full_name, course, group_id
FROM students
WHERE course = 3;

-- 3. ORDER BY: сортировка студентов по ФИО.
SELECT id, full_name, group_id
FROM students
ORDER BY full_name ASC;

-- 4. INNER JOIN: студенты и названия их групп.
SELECT
    s.full_name,
    g.name AS group_name,
    f.name AS faculty_name
FROM students AS s
JOIN groups AS g ON g.id = s.group_id
JOIN faculties AS f ON f.id = g.faculty_id
ORDER BY s.full_name;

-- 5. LEFT JOIN: все студенты и количество выставленных оценок.
SELECT
    s.full_name,
    COUNT(ss.subject_id) AS subjects_count
FROM students AS s
LEFT JOIN student_subjects AS ss ON ss.student_id = s.id
GROUP BY s.id, s.full_name
ORDER BY subjects_count DESC, s.full_name;

-- 6. GROUP BY: количество студентов в каждой группе.
SELECT
    g.name AS group_name,
    COUNT(s.id) AS students_count
FROM groups AS g
LEFT JOIN students AS s ON s.group_id = g.id
GROUP BY g.id, g.name
ORDER BY students_count DESC;

-- 7. HAVING: группы со средним баллом выше 4.2.
SELECT
    g.name AS group_name,
    ROUND(AVG(ss.grade), 2) AS average_grade
FROM groups AS g
JOIN students AS s ON s.group_id = g.id
JOIN student_subjects AS ss ON ss.student_id = s.id
GROUP BY g.id, g.name
HAVING AVG(ss.grade) > 4.2;

-- 8. COUNT: общее количество студентов.
SELECT COUNT(*) AS students_count
FROM students;

-- 9. AVG и SUM: средняя трудоёмкость и сумма кредитов дисциплин.
SELECT
    COUNT(*) AS subjects_count,
    ROUND(AVG(credits), 2) AS average_credits,
    SUM(credits) AS total_credits
FROM subjects;

-- 10. INSERT: добавление нового студента.
BEGIN;

INSERT INTO students (full_name, email, course, group_id)
VALUES ('Демонов Пётр Алексеевич', 'demo@university.ru', 1, 1);

-- 11. UPDATE: изменение курса добавленного студента.
UPDATE students
SET course = 2
WHERE email = 'demo@university.ru';

-- 12. DELETE: удаление добавленного студента.
DELETE FROM students
WHERE email = 'demo@university.ru';

ROLLBACK;

-- 13. Подзапрос: студенты со средним баллом выше общего среднего.
SELECT
    s.full_name,
    ROUND(AVG(ss.grade), 2) AS average_grade
FROM students AS s
JOIN student_subjects AS ss ON ss.student_id = s.id
GROUP BY s.id, s.full_name
HAVING AVG(ss.grade) > (
    SELECT AVG(grade)
    FROM student_subjects
)
ORDER BY average_grade DESC;

-- 14. Несколько условий: студенты 3–4 курсов из групп 2 и 3
--     с университетской почтой.
SELECT id, full_name, course, group_id, email
FROM students
WHERE course BETWEEN 3 AND 4
  AND group_id IN (2, 3)
  AND email LIKE '%@university.ru'
ORDER BY course, full_name;

-- 15. Запрос по нескольким таблицам: студент — группа — предмет — оценка.
SELECT
    s.full_name,
    g.name AS group_name,
    sub.name AS subject_name,
    ss.grade
FROM students AS s
JOIN groups AS g ON g.id = s.group_id
JOIN student_subjects AS ss ON ss.student_id = s.id
JOIN subjects AS sub ON sub.id = ss.subject_id
WHERE s.id = 1
ORDER BY sub.name;

-- 16. Связь N:M: все оценки студента с названиями дисциплин.
SELECT
    s.full_name,
    sub.name AS subject_name,
    sub.credits,
    ss.grade
FROM students AS s
JOIN student_subjects AS ss ON ss.student_id = s.id
JOIN subjects AS sub ON sub.id = ss.subject_id
ORDER BY s.full_name, sub.name;

-- 17. LEFT JOIN + подзапрос: студенты без оценок (в seed-данных пусто).
SELECT s.id, s.full_name
FROM students AS s
LEFT JOIN student_subjects AS ss ON ss.student_id = s.id
WHERE ss.student_id IS NULL;

-- 18. Транзакция: создание студента и выставление двух оценок.
--     При ошибке любая из операций может быть отменена через ROLLBACK.
BEGIN;

INSERT INTO students (full_name, email, course, group_id)
VALUES ('Транзакционный Студент', 'transaction@university.ru', 1, 1);

INSERT INTO student_subjects (student_id, subject_id, grade)
SELECT id, 1, 5
FROM students
WHERE email = 'transaction@university.ru';

INSERT INTO student_subjects (student_id, subject_id, grade)
SELECT id, 2, 4
FROM students
WHERE email = 'transaction@university.ru';

ROLLBACK;

-- Дополнительно: проверка использования индекса по группе.
EXPLAIN QUERY PLAN
SELECT id, full_name
FROM students
WHERE group_id = 1;
