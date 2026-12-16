import json
import logging
from typing import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from agents.crew import answer, run_crew
from routers.deps import require_session

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chat"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str = Field(min_length=8, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")
    agent_mode: str = "crew"
    beach_context: dict = Field(default_factory=dict)


class ChatResponse(BaseModel):
    response: str
    session_id: str
    agent_mode: str = "crew"


async def _stream_agent(message: str, session_id: str) -> AsyncIterator[str]:
    try:
        yield f"data: {json.dumps({'type': 'start', 'agent': 'Dispatcher'})}\n\n"
        async for event in run_crew(message, session_id):
            yield f"data: {json.dumps(event)}\n\n"
    except Exception:
        logger.exception("Crew stream error")
        yield f"data: {json.dumps({'type': 'token', 'content': 'The crew hit an error and did not invent a safety score. Try again in a moment.'})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"


@router.post("/chat/stream")
async def chat_stream(body: ChatRequest, session_id: str = Depends(require_session)):
    if body.session_id != session_id:
        raise HTTPException(403, "Session id does not match the token")
    return StreamingResponse(
        _stream_agent(body.message, session_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/chat")
async def chat(body: ChatRequest, session_id: str = Depends(require_session)) -> ChatResponse:
    if body.session_id != session_id:
        raise HTTPException(403, "Session id does not match the token")
    text = await answer(body.message, session_id)
    return ChatResponse(response=text, session_id=session_id, agent_mode="crew")
