import logging
from collections import Counter
from typing import Callable, Protocol

from .models import EventType, GradeEvent

logger = logging.getLogger("lab8.grades")


class Observer(Protocol):
    """Наблюдатель за событиями выставления/изменения оценки."""

    def update(self, event: GradeEvent) -> None: ...


class GradeSubject:
    """Источник событий: хранит наблюдателей и рассылает им события."""

    def __init__(self) -> None:
        self._observers: list[Observer] = []

    def attach(self, observer: Observer) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: Observer) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: GradeEvent) -> None:
        for observer in list(self._observers):
            observer.update(event)

    @property
    def observers(self) -> list[Observer]:
        return list(self._observers)


class StudentNotificationObserver:
    """Наблюдатель 1: уведомление студента."""

    def __init__(self, output_fn: Callable[[str], None] | None = None) -> None:
        self._output = output_fn
        self.notifications: list[dict[str, str]] = []

    def update(self, event: GradeEvent) -> None:
        action = "изменена" if event.event_type is EventType.GRADE_UPDATED else "выставлена"
        message = (
            f"Студент {event.student.full_name}: по курсу «{event.course.title}» "
            f"{action} оценка {event.grade.value} — {event.result.text}"
        )
        self.notifications.append(
            {
                "recipient": event.student.email,
                "student": event.student.full_name,
                "course": event.course.title,
                "message": message,
            }
        )
        if self._output is not None:
            self._output(f"[УВЕДОМЛЕНИЕ -> {event.student.email}] {message}")


class GradeLoggerObserver:
    """Наблюдатель 2: журналирование изменения оценки."""

    def __init__(self, output_fn: Callable[[str], None] | None = None) -> None:
        self._output = output_fn
        self.records: list[dict[str, object]] = []

    def update(self, event: GradeEvent) -> None:
        record: dict[str, object] = {
            "time": event.grade.graded_at,
            "event": event.event_type.value,
            "student_id": event.student.id,
            "course_id": event.course.id,
            "grade_id": event.grade.id,
            "value": event.grade.value,
            "mode": event.grade.mode.value,
            "result": event.result.text,
        }
        self.records.append(record)
        logger.info(
            "Оценка %s: студент=%s курс=%s значение=%s результат=%s",
            event.event_type.value,
            event.student.id,
            event.course.id,
            event.grade.value,
            event.result.text,
        )
        if self._output is not None:
            self._output(
                f"[ЖУРНАЛ] {event.event_type.value}: student={event.student.id}, "
                f"course={event.course.id}, grade={event.grade.value}, "
                f"result={event.result.text}"
            )


class StatisticsObserver:
    """Наблюдатель 3: накопление статистики по событиям оценивания."""

    def __init__(self) -> None:
        self.total_events = 0
        self.passed = 0
        self.failed = 0
        self.grade_sum = 0
        self.by_mode: Counter[str] = Counter()
        self.by_event: Counter[str] = Counter()

    def update(self, event: GradeEvent) -> None:
        self.total_events += 1
        self.grade_sum += event.grade.value
        if event.result.passed:
            self.passed += 1
        else:
            self.failed += 1
        self.by_mode[event.grade.mode.value] += 1
        self.by_event[event.event_type.value] += 1

    def get_statistics(self) -> dict[str, object]:
        average = (
            round(self.grade_sum / self.total_events, 2)
            if self.total_events
            else 0.0
        )
        return {
            "total_events": self.total_events,
            "passed": self.passed,
            "failed": self.failed,
            "average_grade": average,
            "by_mode": dict(self.by_mode),
            "by_event": dict(self.by_event),
        }
