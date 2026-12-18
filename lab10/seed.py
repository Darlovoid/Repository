from models import Student


def sample_students() -> list[Student]:
    """Демонстрационный набор данных для запуска сервера и клиента."""
    return [
        Student(
            id=1,
            full_name="Иванов Алексей Сергеевич",
            group="ИВТ-21",
            course=2,
            average_grade=4.8,
            email="a.ivanov@university.ru",
        ),
        Student(
            id=2,
            full_name="Петрова Мария Андреевна",
            group="ИВТ-21",
            course=2,
            average_grade=5.0,
            email="m.petrova@university.ru",
        ),
        Student(
            id=3,
            full_name="Сидоров Павел Игоревич",
            group="ПИ-22",
            course=3,
            average_grade=3.6,
            email="p.sidorov@university.ru",
        ),
        Student(
            id=4,
            full_name="Кузнецова Анна Дмитриевна",
            group="ПИ-22",
            course=3,
            average_grade=4.4,
            email="a.kuznetsova@university.ru",
        ),
        Student(
            id=5,
            full_name="Смирнов Дмитрий Олегович",
            group="ИБ-20",
            course=4,
            average_grade=2.9,
            email="d.smirnov@university.ru",
        ),
        Student(
            id=6,
            full_name="Волкова Елена Викторовна",
            group="ИБ-20",
            course=4,
            average_grade=4.9,
            email="e.volkova@university.ru",
        ),
    ]
