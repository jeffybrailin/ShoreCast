"""Deliver a watch event to the browser that owns the session.

The API process writes straight to its WebSocket map. A separate worker
publishes the same event with Postgres NOTIFY, and the API listens.
"""
import asyncio
import json
import logging

logger = logging.getLogger(__name__)


async def deliver(event: dict):
    session_id = event.get("session_id")
    if not session_id:
        logger.warning("Dropped %s with no session", event.get("type"))
        return
    from routers.ws import manager
    await manager.send_to(session_id, event)


async def listen_for_events(stop: asyncio.Event):
    from config import get_settings
    from db.connection import get_pool

    if get_pool() is None:
        return
    try:
        import asyncpg
        connection = await asyncpg.connect(get_settings().database_url)
    except Exception as exc:
        logger.warning("Alert listener not started: %s", exc)
        return

    def _on_notify(_connection, _pid, _channel, payload):
        try:
            event = json.loads(payload)
        except json.JSONDecodeError:
            return
        asyncio.get_running_loop().create_task(deliver(event))

    await connection.add_listener("shorecast_events", _on_notify)
    logger.info("Listening for worker alerts")
    try:
        await stop.wait()
    finally:
        await connection.close()
