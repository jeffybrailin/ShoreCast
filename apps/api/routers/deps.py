"""Session gate. A token proves the caller owns the session id."""
from fastapi import Header, HTTPException

from config import get_settings
from persistence.store import get_store


async def require_session(
    x_session_id: str = Header(default=""),
    x_session_token: str = Header(default=""),
) -> str:
    settings = get_settings()
    store = get_store()
    if settings.app_env == "production" and store.kind != "postgres":
        raise HTTPException(status_code=503, detail="Postgres persistence is required in production")
    if len(x_session_id) < 8 or len(x_session_id) > 80 or len(x_session_token) < 16:
        raise HTTPException(status_code=401, detail="Session token is missing or no longer valid")
    if not await store.session_ok(x_session_id, x_session_token):
        raise HTTPException(status_code=401, detail="Session token is missing or no longer valid")
    return x_session_id
