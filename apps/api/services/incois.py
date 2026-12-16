import httpx
import logging
from cache.redis_client import cache_get, cache_set

logger = logging.getLogger(__name__)


async def get_incois_alerts(lat: float, lon: float) -> list[dict]:
    """INCOIS is not wired. An empty list means no official bulletin, not an all-clear."""
    cache_key = f"incois:{lat:.2f}:{lon:.2f}"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    # No stable public INCOIS JSON feed is wired here. An invented bulletin
    # used to pull every suitability score down, so a missing feed is no alert.
    await cache_set(cache_key, [], ttl=900)
    return []
