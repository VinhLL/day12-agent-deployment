"""Redis-backed sliding window rate limiter."""
import time
import uuid

from fastapi import HTTPException

from app.config import settings
from app.redis_client import get_redis

WINDOW_SECONDS = 60


def _rate_key(user_id: str) -> str:
    return f"rate:{user_id}"


def check_rate_limit(user_id: str) -> dict:
    redis_client = get_redis()
    now = time.time()
    key = _rate_key(user_id)

    redis_client.zremrangebyscore(key, 0, now - WINDOW_SECONDS)
    current = redis_client.zcard(key)

    if current >= settings.rate_limit_per_minute:
        retry_after = 1
        oldest = redis_client.zrange(key, 0, 0, withscores=True)
        if oldest:
            retry_after = max(1, int(oldest[0][1] + WINDOW_SECONDS - now) + 1)
        raise HTTPException(
            status_code=429,
            detail={
                "error": "Rate limit exceeded",
                "limit": settings.rate_limit_per_minute,
                "window_seconds": WINDOW_SECONDS,
                "retry_after_seconds": retry_after,
            },
            headers={"Retry-After": str(retry_after)},
        )

    member = f"{now}:{uuid.uuid4().hex}"
    redis_client.zadd(key, {member: now})
    redis_client.expire(key, WINDOW_SECONDS)

    return {
        "limit": settings.rate_limit_per_minute,
        "remaining": max(0, settings.rate_limit_per_minute - (current + 1)),
        "window_seconds": WINDOW_SECONDS,
    }
