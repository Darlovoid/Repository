import json
import time
from threading import Lock
from typing import Protocol

try:
    import redis
except ImportError:  # pragma: no cover - зависит от окружения
    redis = None


class ScheduleCache(Protocol):
    """Минимальный интерфейс кэша, используемый сервисом расписания."""

    backend: str

    def get(self, key: str) -> str | None: ...

    def set(self, key: str, value: str) -> None: ...

    def expire(self, key: str, ttl: int) -> None: ...

    def delete(self, key: str) -> None: ...

    def increment(self, key: str) -> int: ...

    def ping(self) -> bool: ...


class InMemoryScheduleCache:
    """Локальная имитация Redis для запуска без внешнего сервера.

    Используется как резервный вариант и в тестах. Семантика операций
    повторяет используемые команды Redis: GET, SET, EXPIRE, DELETE, INCR.
    """

    backend = "memory"

    def __init__(self) -> None:
        self._values: dict[str, str] = {}
        self._expires_at: dict[str, float] = {}
        self._counters: dict[str, int] = {}
        self._lock = Lock()

    def get(self, key: str) -> str | None:
        with self._lock:
            expires_at = self._expires_at.get(key)
            if expires_at is not None and expires_at <= time.monotonic():
                self._values.pop(key, None)
                self._expires_at.pop(key, None)
                return None
            return self._values.get(key)

    def set(self, key: str, value: str) -> None:
        with self._lock:
            self._values[key] = value
            self._expires_at.pop(key, None)

    def expire(self, key: str, ttl: int) -> None:
        with self._lock:
            if key in self._values:
                self._expires_at[key] = time.monotonic() + ttl

    def delete(self, key: str) -> None:
        with self._lock:
            self._values.pop(key, None)
            self._expires_at.pop(key, None)
            self._counters.pop(key, None)

    def increment(self, key: str) -> int:
        with self._lock:
            value = self._counters.get(key, 0) + 1
            self._counters[key] = value
            self._values[key] = str(value)
            return value

    def ping(self) -> bool:
        return True


class RedisScheduleCache:
    """Кэш расписания в Redis."""

    backend = "redis"

    def __init__(self, url: str = "redis://127.0.0.1:6379/0") -> None:
        if redis is None:
            raise RuntimeError("Пакет redis не установлен")
        self.client = redis.Redis.from_url(
            url,
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        if not self.client.ping():
            raise RuntimeError("Redis не отвечает")

    def get(self, key: str) -> str | None:
        return self.client.get(key)

    def set(self, key: str, value: str) -> None:
        self.client.set(key, value)

    def expire(self, key: str, ttl: int) -> None:
        self.client.expire(key, ttl)

    def delete(self, key: str) -> None:
        self.client.delete(key)

    def increment(self, key: str) -> int:
        return int(self.client.incr(key))

    def ping(self) -> bool:
        try:
            return bool(self.client.ping())
        except Exception:
            return False


def create_schedule_cache(redis_url: str | None = None) -> ScheduleCache:
    """Подключиться к Redis или вернуть локальный резервный кэш."""
    if redis_url:
        try:
            return RedisScheduleCache(redis_url)
        except Exception as error:
            print(f"[CACHE] Redis недоступен ({error}); используется память")
    return InMemoryScheduleCache()


def schedule_json(lessons: list) -> str:
    """Единый формат сериализации расписания в кэш."""
    return json.dumps(
        [lesson.to_dict() for lesson in lessons],
        ensure_ascii=False,
    )
