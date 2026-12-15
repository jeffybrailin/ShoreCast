import json
import logging
from typing import AsyncIterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agents.crew import answer, run_crew

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chat"])


class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    agent_mode: str = "planner"
    beach_context: dict = {}


class ChatResponse(BaseModel):
    response: str
    session_id: str
    agent_mode: str = "crew"


async def _stream_agent(request: ChatRequest) -> AsyncIterator[str]:
    try:
        yield f"data: {json.dumps({'type': 'start', 'agent': 'Dispatcher'})}\n\n"
        async for event in run_crew(request.message, request.session_id):
            yield f"data: {json.dumps(event)}\n\n"
    except Exception as exc:
        logger.exception("Crew stream error")
        yield f"data: {json.dumps({'type': 'token', 'content': f'Crew error: {exc}'})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    return StreamingResponse(
        _stream_agent(request),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/chat")
async def chat(request: ChatRequest) -> ChatResponse:
    text = await answer(request.message, request.session_id)
    return ChatResponse(response=text, session_id=request.session_id, agent_mode="crew")
