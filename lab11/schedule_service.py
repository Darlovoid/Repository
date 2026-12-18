import json

from cache import ScheduleCache, schedule_json
from exceptions import GroupNotFoundError, ValidationError
from models import Lesson
from repository import LessonRepository


class ScheduleService:
    """Расписание: PostgreSQL/SQLite как источник, Redis как кэш (cache-aside)."""

    def __init__(
        self,
        repository: LessonRepository,
        cache: ScheduleCache,
        *,
        ttl: int = 60,
    ) -> None:
        self.repository = repository
        self.cache = cache
        self.ttl = ttl

    def get_schedule(self, group: str) -> tuple[list[Lesson], str]:
        """Вернуть расписание и признак HIT/MISS.

        Алгоритм cache-aside:
        1. Проверить ключ schedule:<group> в Redis.
        2. При попадании вернуть данные из кэша.
        3. При промахе прочитать SQLite, записать в Redis и задать TTL.
        """
        group_name = self._normalize_group(group)
        if not self.repository.group_exists(group_name):
            raise GroupNotFoundError(
                f"Группа {group_name} не найдена",
                code="GROUP_NOT_FOUND",
            )

        key = self._schedule_key(group_name)
        cached = self.cache.get(key)
        if cached is not None:
            try:
                payload = json.loads(cached)
                lessons = [Lesson(**item) for item in payload]
            except (ValueError, TypeError):
                # Повреждённое значение не должно ломать API.
                self.cache.delete(key)
            else:
                return lessons, "HIT"

        lessons = self.repository.get_by_group(group_name)
        self.cache.set(key, schedule_json(lessons))
        self.cache.expire(key, self.ttl)
        return lessons, "MISS"

    def invalidate(self, group: str) -> None:
        """Удалить расписание группы из кэша (cache invalidation)."""
        group_name = self._normalize_group(group)
        if not self.repository.group_exists(group_name):
            raise GroupNotFoundError(
                f"Группа {group_name} не найдена",
                code="GROUP_NOT_FOUND",
            )
        self.cache.delete(self._schedule_key(group_name))

    def register_view(self, group: str) -> int:
        """Увеличить счётчик просмотров расписания в Redis (INCR)."""
        group_name = self._normalize_group(group)
        if not self.repository.group_exists(group_name):
            raise GroupNotFoundError(
                f"Группа {group_name} не найдена",
                code="GROUP_NOT_FOUND",
            )
        return self.cache.increment(self._views_key(group_name))

    def get_views(self, group: str) -> int:
        """Прочитать счётчик без инкремента."""
        group_name = self._normalize_group(group)
        if not self.repository.group_exists(group_name):
            raise GroupNotFoundError(
                f"Группа {group_name} не найдена",
                code="GROUP_NOT_FOUND",
            )
        value = self.cache.get(self._views_key(group_name))
        return int(value) if value is not None else 0

    @property
    def backend(self) -> str:
        return self.cache.backend

    @staticmethod
    def _normalize_group(group: str) -> str:
        if not isinstance(group, str):
            raise ValidationError(
                "Название группы должно быть строкой",
                code="INVALID_GROUP",
            )
        normalized = group.strip()
        if not normalized:
            raise ValidationError(
                "Название группы не может быть пустым",
                code="EMPTY_GROUP",
            )
        return normalized

    @staticmethod
    def _schedule_key(group: str) -> str:
        return f"schedule:{group.casefold()}"

    @staticmethod
    def _views_key(group: str) -> str:
        return f"schedule:views:{group.casefold()}"
