"""Redis client utilities shared across modules."""
from redis import Redis
from redis.exceptions import RedisError

from app.config import settings

_redis_client: Redis | None = None


def get_redis() -> Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    return _redis_client


def ping_redis() -> bool:
    try:
        return bool(get_redis().ping())
    except RedisError:
        return False


def close_redis() -> None:
    global _redis_client
    if _redis_client is not None:
        _redis_client.close()
        _redis_client = None
