"""Session turns and beach watches. The active store is Postgres or JSON files."""
from persistence.store import get_store


async def remember(session_id: str, role: str, content: str, meta: dict | None = None):
    await get_store().remember(session_id, role, content, meta)


async def recent(session_id: str, limit: int = 8) -> list[dict]:
    return await get_store().recent(session_id, limit)


async def last_focus(session_id: str) -> dict | None:
    return await get_store().last_focus(session_id)


async def add_watch(watch: dict):
    await get_store().add_watch(watch)


async def list_watches() -> list[dict]:
    return await get_store().list_watches()


async def update_watch(session_id: str, beach_id: str, **fields):
    await get_store().update_watch(session_id, beach_id, **fields)
