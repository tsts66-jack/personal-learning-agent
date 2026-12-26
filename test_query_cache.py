import pytest
import redis
import query_cache


class FakeRedis:
    def __init__(self):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def setex(self, key, ttl, value):
        self.data[key] = value

    def incr(self, key):
        value = int(self.data.get(key, 0)) + 1
        self.data[key] = str(value)
        return value


@pytest.fixture
def cache_setup(monkeypatch):
    fake_redis = FakeRedis()
    calls = []

    def fake_search(query, **options):
        calls.append(query)

        results = [
            ((1, "Redis", "缓存笔记", "课堂笔记", "concept"), 0.5)
        ]

        origins = {
            1: {"method": "hybrid"}
        }

        return results, origins

    monkeypatch.setattr(query_cache, "redis_client", fake_redis)
    monkeypatch.setattr(query_cache, "hybrid_search", fake_search)

    return fake_redis, calls


def test_cache_hit(cache_setup):
    _, calls = cache_setup

    first = query_cache.cached_hybrid_search("Redis", limit=8)
    second = query_cache.cached_hybrid_search("Redis", limit=8)

    assert first == second
    assert len(calls) == 1


def test_cache_invalidation(cache_setup):
    _, calls = cache_setup

    query_cache.cached_hybrid_search("Redis", limit=8)
    query_cache.invalidate_query_cache()
    query_cache.cached_hybrid_search("Redis", limit=8)

    assert len(calls) == 2


def test_different_options(cache_setup):
    _, calls = cache_setup

    query_cache.cached_hybrid_search("Redis", limit=3)
    query_cache.cached_hybrid_search("Redis", limit=8)

    assert len(calls) == 2


def test_redis_unavailable(cache_setup, monkeypatch):
    fake_redis, calls = cache_setup

    def fail_get(key):
        raise redis.RedisError("模拟 Redis 不可用")

    monkeypatch.setattr(fake_redis, "get", fail_get)

    results, origins = query_cache.cached_hybrid_search("Redis")

    assert len(results) == 1
    assert 1 in origins
    assert len(calls) == 1