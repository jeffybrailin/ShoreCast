import redis.asyncio as aioredis
import logging
import json
from typing import Any, Optional
from config import get_settings

logger = logging.getLogger(__name__)
_redis: aioredis.Redis | None = None


async def init_redis():
    global _redis
    settings = get_settings()
    client = None
    try:
        client = aioredis.from_url(settings.redis_url, decode_responses=True, protocol=2)
        await client.ping()
        _redis = client
        logger.info("Redis connected")
    except Exception as e:
        _redis = None
        if client is not None:
            try:
                await client.aclose()
            except Exception:
                pass
        logger.warning(f"Redis unavailable (running without cache): {e}")


async def close_redis():
    global _redis
    if _redis:
        await _redis.close()


def get_redis() -> aioredis.Redis | None:
    return _redis


async def cache_set(key: str, value: Any, ttl: int = 300):
    if _redis is None:
        return
    try:
        await _redis.setex(key, ttl, json.dumps(value))
    except Exception as exc:
        logger.warning("Redis set skipped: %s", exc)


async def cache_get(key: str) -> Optional[Any]:
    if _redis is None:
        return None
    try:
        val = await _redis.get(key)
    except Exception as exc:
        logger.warning("Redis get skipped: %s", exc)
        return None
    if val:
        return json.loads(val)
    return None


async def force_logout(session_id: str, reason: str = "anomaly_detected"):
    """Sentinel-triggered forced session termination."""
    if _redis is None:
        return
    await _redis.setex(f"logout:{session_id}", 3600, reason)
    await _redis.publish("session_events", json.dumps({
        "event": "FORCE_LOGOUT",
        "session_id": session_id,
        "reason": reason
    }))
    logger.warning(f"Force logout triggered for session {session_id}: {reason}")


async def check_force_logout(session_id: str) -> Optional[str]:
    if _redis is None:
        return None
    return await _redis.get(f"logout:{session_id}")
