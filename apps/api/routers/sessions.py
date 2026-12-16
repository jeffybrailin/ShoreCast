"""Browser sessions. The token is returned once and stored by the client."""
from fastapi import APIRouter, Depends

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
