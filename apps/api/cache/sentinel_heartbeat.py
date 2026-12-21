"""A short-lived, cross-process record of a Warden watch pass, not a safety assessment."""
import asyncio
import json
from datetime import datetime, timezone

from cache.redis_client import get_redis
from config import get_settings


def _key() -> str:
    return f"shorecast:{get_settings().app_env}:sentinel:heartbeat:v1"


async def record_external_pass(*, last_success: str | None, failed: bool, interval: int) -> None:
    redis = get_redis()
    if redis is None:
        return
    stamp = datetime.now(timezone.utc).isoformat()
    payload = {"observed_at": stamp, "last_success": last_success, "failed": failed}
    try:
        await asyncio.wait_for(redis.setex(_key(), max(7200, 3 * interval), json.dumps(payload)), 1.0)
    except Exception:
        # Diagnostics should not stop an otherwise working forecast loop.
        return


async def external_worker_status(interval: int) -> dict:
    unavailable = {"running": False, "last_success": None, "last_error": None, "state": "unavailable", "source": "redis"}
    redis = get_redis()
    if redis is None:
        return unavailable
    try:
        raw = await asyncio.wait_for(redis.get(_key()), 1.0)
        if not raw:
            return unavailable
        payload = json.loads(raw)
        stamp = datetime.fromisoformat(payload["observed_at"])
        age = (datetime.now(timezone.utc) - stamp).total_seconds()
        last = payload.get("last_success")
        failed = payload.get("failed")
        if type(failed) is not bool or age < -15:
            return unavailable
        if last is not None:
            last_stamp = datetime.fromisoformat(last)
            if last_stamp.tzinfo is None or (last_stamp - stamp).total_seconds() > 15:
                return unavailable
        fresh = age <= max(90, 2 * interval + 30)
        state = "stale" if not fresh else "failed" if failed else "current" if last else "unavailable"
        return {"running": state == "current", "state": state, "source": "redis", "last_success": last,
                "last_error": "A worker pass failed." if state == "failed" else None}
    except Exception:
        return unavailable
