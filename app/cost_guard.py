"""Redis-backed monthly budget protection."""
from datetime import datetime, timezone

from fastapi import HTTPException

from app.config import settings
from app.redis_client import get_redis

PRICE_PER_1K_INPUT_TOKENS = 0.00015
PRICE_PER_1K_OUTPUT_TOKENS = 0.0006
SECONDS_PER_32_DAYS = 32 * 24 * 3600


def estimate_tokens(text: str) -> int:
    words = len(text.split())
    return max(1, words * 2)


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    input_cost = (input_tokens / 1000) * PRICE_PER_1K_INPUT_TOKENS
    output_cost = (output_tokens / 1000) * PRICE_PER_1K_OUTPUT_TOKENS
    return round(input_cost + output_cost, 6)


def _budget_key(user_id: str) -> str:
    month_key = datetime.now(timezone.utc).strftime("%Y-%m")
    return f"budget:{user_id}:{month_key}"


def get_budget_status(user_id: str) -> dict:
    redis_client = get_redis()
    used = float(redis_client.get(_budget_key(user_id)) or 0.0)
    return {
        "used_usd": round(used, 6),
        "limit_usd": settings.monthly_budget_usd,
        "remaining_usd": round(max(0.0, settings.monthly_budget_usd - used), 6),
    }


def ensure_budget(user_id: str, estimated_additional_cost: float = 0.0) -> dict:
    status = get_budget_status(user_id)
    if status["used_usd"] + estimated_additional_cost > settings.monthly_budget_usd:
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Monthly budget exceeded",
                "used_usd": status["used_usd"],
                "limit_usd": settings.monthly_budget_usd,
                "remaining_usd": status["remaining_usd"],
            },
        )
    return status


def record_usage(user_id: str, input_tokens: int, output_tokens: int) -> dict:
    redis_client = get_redis()
    cost = estimate_cost(input_tokens, output_tokens)
    key = _budget_key(user_id)
    used = float(redis_client.incrbyfloat(key, cost))
    redis_client.expire(key, SECONDS_PER_32_DAYS)
    return {
        "used_usd": round(used, 6),
        "limit_usd": settings.monthly_budget_usd,
        "remaining_usd": round(max(0.0, settings.monthly_budget_usd - used), 6),
        "last_request_cost_usd": cost,
    }
