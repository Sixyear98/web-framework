"""Redis 单例客户端（验证码 / token 黑名单 / 在线会话），连接参数来自 settings.REDIS_URL。"""

import redis
from django.conf import settings

_client = None


def get_redis() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _client


def set_with_expire(key: str, value: str, seconds: int) -> None:
    get_redis().setex(key, max(int(seconds), 1), value)


def get(key: str):
    return get_redis().get(key)


def delete(key: str) -> None:
    get_redis().delete(key)


def exists(key: str) -> bool:
    return bool(get_redis().exists(key))


def keys(pattern: str):
    return list(get_redis().keys(pattern))


def ping() -> bool:
    return bool(get_redis().ping())
