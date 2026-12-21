"""Persistent beach watch. Run beside the API, not inside it, in production.

    python -m workers.sentinel

The process stores watches, alert signatures, and forecast baselines in
Postgres, takes a lease so a second copy stays idle, and publishes events
with NOTIFY. The API process owns the WebSockets and forwards them.
"""
import asyncio
import logging
import sys

from agents.sentinel import sentinel_loop, stop_sentinel
from cache.redis_client import close_redis, init_redis
from config import get_settings
from db.connection import close_db, init_db
from persistence.store import init_store

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("shorecast.worker")


async def main():
    await init_db()
    await init_redis()
    store = await init_store()
    if store.kind != "postgres":
        logger.error("The watch worker needs Postgres. The file store cannot reach API WebSockets.")
        sys.exit(1)
    try:
        await sentinel_loop(interval_seconds=get_settings().sentinel_interval_seconds, publish=True)
    finally:
        stop_sentinel()
        await close_db()
        await close_redis()


if __name__ == "__main__":
    asyncio.run(main())
