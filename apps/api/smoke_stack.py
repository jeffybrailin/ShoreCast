"""Exercise a disposable ShoreCast stack. Never uses a personal session."""
import asyncio
import json
import os
from contextlib import AsyncExitStack
from urllib.parse import urlsplit

import asyncpg
import httpx
import websockets


async def check():
    dsn = os.environ["DATABASE_URL"]
    if urlsplit(dsn).hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError("Use a disposable local database")
    async with AsyncExitStack() as stack:
        client = await stack.enter_async_context(httpx.AsyncClient(
            base_url="http://127.0.0.1:8000", trust_env=False, timeout=10
        ))
        for attempt in range(30):
            try:
                ready = (await client.get("/api/ready")).raise_for_status().json()
                if ready["worker_heartbeat"].get("state") == "current":
                    break
            except (httpx.ConnectError, httpx.HTTPStatusError):
                pass
            await asyncio.sleep(1)
        else:
            raise RuntimeError("API or external worker did not become ready")
        assert ready["persistence"] == "postgres" and ready["database"] and ready["redis"]
        assert (await client.get("/api/health")).raise_for_status().json()["beach_count"] > 0

        async def cleanup(headers):
            (await client.delete("/api/sessions", headers=headers)).raise_for_status()

        async def connect():
            session = (await client.post("/api/sessions")).raise_for_status().json()
            sid = session["session_id"]
            headers = {"X-Session-Id": sid, "X-Session-Token": session["token"]}
            stack.push_async_callback(cleanup, headers)
            ticket = (await client.post("/api/sessions/ws-ticket", headers=headers)).raise_for_status().json()["ticket"]
            socket = await stack.enter_async_context(websockets.connect(
                f"ws://127.0.0.1:8000/ws/alerts/{sid}?ticket={ticket}"
            ))
            hello = json.loads(await socket.recv())
            assert hello["type"] == "connected" and hello["session_id"] == sid
            return sid, headers, socket

        sid, headers, first = await connect()
        other_id, _, second = await connect()
        async with client.stream("POST", "/api/chat/stream", headers=headers,
                                 json={"session_id": sid, "message": "Hello"}) as response:
            response.raise_for_status()
            assert response.headers["content-type"].startswith("text/event-stream")
            events = [json.loads(line[6:]) async for line in response.aiter_lines() if line.startswith("data: ")]
            assert events[0]["type"] == "start" and events[-1]["type"] == "done"
            reply = "".join(e["content"] for e in events if e["type"] == "token")
            history = (await client.get("/api/sessions/history", headers=headers)).raise_for_status().json()
            assert reply and history["messages"][-1] == {"role": "assistant", "content": reply}

        db = await asyncpg.connect(dsn)
        stack.push_async_callback(db.close)
        # Each connection must receive only its own notification, in order.
        for target, socket in [(sid, first), (other_id, second)]:
            event = {"type": "smoke", "session_id": target}
            await db.execute("SELECT pg_notify('shorecast_events', $1)", json.dumps(event))
            assert json.loads(await asyncio.wait_for(socket.recv(), 4)) == event
        for socket in [first, second]:
            await socket.send('{"type":"ping"}')
            assert json.loads(await asyncio.wait_for(socket.recv(), 4))["type"] == "pong"
    print("Stack passed: catalog, worker heartbeat, SSE, history, two isolated sockets and cleanup")


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(check(), timeout=60))
