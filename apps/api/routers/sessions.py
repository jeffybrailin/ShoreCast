"""Browser sessions. The token is returned once and stored by the client."""
from fastapi import APIRouter, Depends, Header, HTTPException

from persistence.store import get_store
from routers.deps import require_session

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.post("")
async def create_session():
    return await get_store().create_session()


@router.get("/history")
async def history(session_id: str = Depends(require_session)):
    turns = await get_store().recent(session_id, 24)
    plans = await get_store().list_itineraries(session_id)
    return {
        "session_id": session_id,
        "messages": [{"role": turn["role"], "content": turn["content"]} for turn in turns],
        "itineraries": plans,
    }


@router.post("/ws-ticket")
async def ws_ticket(
    session_id: str = Depends(require_session),
    x_session_token: str = Header(default=""),
):
    ticket = await get_store().issue_ws_ticket(session_id, x_session_token)
    if not ticket:
        raise HTTPException(status_code=401, detail="Session token is missing or no longer valid")
    return {"ticket": ticket, "expires_in": 60}


@router.post("/logout")
async def logout(session_id: str = Depends(require_session)):
    """Revoke the bearer. Rows stay until the caller deletes the session."""
    await get_store().revoke_session(session_id)
    return {"revoked": True}


@router.delete("")
async def delete_current_session(session_id: str = Depends(require_session)):
    """Remove this session and the rows it owns. Other sessions stay."""
    await get_store().delete_session(session_id)
    return {"deleted": True}
