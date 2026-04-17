"""Conversation storage backed by Redis."""
import json
from datetime import datetime, timezone

from app.config import settings
from app.redis_client import get_redis


def _history_key(user_id: str) -> str:
    return f"history:{user_id}"


def get_history(user_id: str, limit: int | None = None) -> list[dict]:
    redis_client = get_redis()
    raw_messages = redis_client.lrange(_history_key(user_id), 0, -1)
    messages = [json.loads(item) for item in raw_messages]
    if limit is not None:
        return messages[-limit:]
    return messages


def append_message(user_id: str, role: str, content: str) -> dict:
    entry = {
        "role": role,
        "content": content,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    redis_client = get_redis()
    key = _history_key(user_id)
    redis_client.rpush(key, json.dumps(entry, ensure_ascii=False))
    redis_client.ltrim(key, -settings.history_max_messages, -1)
    redis_client.expire(key, settings.history_ttl_seconds)
    return entry


def history_size(user_id: str) -> int:
    return get_redis().llen(_history_key(user_id))
