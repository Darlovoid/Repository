import time

from cache import InMemoryScheduleCache


def test_cache_set_get_delete_and_expire():
    cache = InMemoryScheduleCache()

    cache.set("schedule:test", '{"ok": true}')
    assert cache.get("schedule:test") == '{"ok": true}'

    cache.expire("schedule:test", 1)
    assert cache.get("schedule:test") is not None

    cache.expire("schedule:test", 0)
    assert cache.get("schedule:test") is None

    cache.set("another", "value")
    cache.delete("another")
    assert cache.get("another") is None


def test_cache_increment():
    cache = InMemoryScheduleCache()

    assert cache.increment("views") == 1
    assert cache.increment("views") == 2
    assert cache.get("views") == "2"


def test_cache_ttl_expires(monkeypatch):
    cache = InMemoryScheduleCache()
    cache.set("key", "value")

    current = time.monotonic()
    monkeypatch.setattr(time, "monotonic", lambda: current)
    cache.expire("key", 10)

    monkeypatch.setattr(time, "monotonic", lambda: current + 11)
    assert cache.get("key") is None
