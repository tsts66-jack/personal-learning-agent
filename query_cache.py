import hashlib
import json

import redis

from hybrid_retrieval import hybrid_search

redis_client = redis.Redis(
    host="localhost",
    port=6379,
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2
)

CACHE_TTL = 300
CACHE_VERSION = "v1"
CACHE_GENERATION_KEY = "learning_agent:cache_generation"


def invalidate_query_cache():
    try:
        redis_client.incr(CACHE_GENERATION_KEY)
        print("查询缓存已失效")
    except redis.RedisError:
        print("Redis 不可用，缓存失效操作未完成")


def make_cache_key(query, options, generation):
    data = json.dumps(
        [CACHE_VERSION, generation, query.strip(), options],
        ensure_ascii=False,
        sort_keys=True
    )
    digest = hashlib.sha256(data.encode("utf-8")).hexdigest()
    return f"learning_agent:query:{digest}"

def cached_hybrid_search(query, **options):


    try:
        generation = redis_client.get(CACHE_GENERATION_KEY) or "0"
        key = make_cache_key(query, options, generation)
        cached = redis_client.get(key)
    except redis.RedisError:
        print("Redis 不可用，执行正常检索")
        return hybrid_search(query, **options)

    if cached is not None:
        print("Redis 缓存命中")
        data = json.loads(cached)

        results = [
            (tuple(row), score)
            for row, score in data["results"]
        ]
        origins = {
            int(k): v
            for k, v in data["origins"].items()
        }

        return results, origins

    print("Redis 缓存未命中")
    results, origins = hybrid_search(query, **options)

    try:
        payload = json.dumps(
            {"results": results, "origins": origins},
            ensure_ascii=False
        )
        redis_client.setex(key, CACHE_TTL, payload)
    except (redis.RedisError, TypeError):
        print("缓存写入失败，返回检索结果")

    return results, origins