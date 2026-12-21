"""WebSocket hub. A connection is accepted only with a single-use ticket."""
import asyncio
import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from persistence.store import get_store

logger = logging.getLogger(__name__)
router = APIRouter(tags=["websocket"])


class ConnectionManager:
    def __init__(self):
        self._connections: dict[str, WebSocket] = {}

    async def connect(self, session_id: str, ws: WebSocket):
        self._connections[session_id] = ws
        logger.info("WS connected: %s (total=%s)", session_id, len(self._connections))

    def disconnect(self, session_id: str):
        self._connections.pop(session_id, None)
        logger.info("WS disconnected: %s", session_id)

    async def send_to(self, session_id: str, message: dict):
        ws = self._connections.get(session_id)
        if not ws:
            return
        try:
            await ws.send_text(json.dumps(message))
        except Exception:
            self.disconnect(session_id)


manager = ConnectionManager()


async def broadcast_alert(message: dict):
    """Backward-compatible entry. Session events stay on that session."""
    session_id = message.get("session_id")
    if session_id:
        await manager.send_to(session_id, message)


@router.websocket("/ws/alerts/{session_id}")
async def ws_alerts(websocket: WebSocket, session_id: str):
    # The long-lived session token must not authenticate this socket.
    ticket = "" if websocket.query_params.get("token") else websocket.query_params.get("ticket", "")
    await websocket.accept()
    if not await get_store().consume_ws_ticket(session_id, ticket):
        await websocket.close(code=1008)
        return
    await manager.connect(session_id, websocket)
    try:
        await websocket.send_text(json.dumps({
            "type": "connected",
            "session_id": session_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "message": "Shorecast real-time alerts active",
        }))
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                try:
                    msg = json.loads(data)
                except json.JSONDecodeError:
                    continue
                if msg.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong", "timestamp": datetime.now(timezone.utc).isoformat()}))
            except asyncio.TimeoutError:
                await websocket.send_text(json.dumps({"type": "ping"}))
    except WebSocketDisconnect:
        manager.disconnect(session_id)
