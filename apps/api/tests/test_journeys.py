import json

import pytest
from fastapi.testclient import TestClient

from agents.crew import answer
from agents.sentinel import watch_once
from persistence.store import FileStore, get_store
from routers.ws import manager
from tests.conftest import ROOT
from tests.forecasts import marine, weather


@pytest.fixture
def calm(monkeypatch):
    async def marine_fetch(*args, **kwargs):
        return marine(0.6)

    async def weather_fetch(*args, **kwargs):
        return weather()

    async def empty(*args, **kwargs):
        return []

    async def narrate(message, draft, history):
        return draft

    monkeypatch.setattr("agents.crew.get_marine_data", marine_fetch)
    monkeypatch.setattr("agents.crew.get_weather_data", weather_fetch)
    monkeypatch.setattr("agents.crew.query_amenities", empty)
    monkeypatch.setattr("agents.crew.query_tourist_attractions", empty)
    monkeypatch.setattr("agents.crew.get_gdacs_alerts", empty)
    monkeypatch.setattr("agents.crew._narrate", narrate)


async def _session():
    return await get_store().create_session()


@pytest.mark.asyncio
async def test_kudle_swim_journey(calm):
    session = await _session()
    text = await answer("Is Kudle Beach safe for a swim?", session["session_id"])
    assert "Kudle Beach" in text
    assert "Open-Meteo" in text
    assert "/100" in text
    assert "official" in text.lower()
    runs = await get_store().agent_history(session["session_id"])
    names = {row["agent"] for row in runs}
    assert names >= {"Dispatcher", "Hydrographer", "Naturalist", "Concierge", "Warden", "Navigator"}


@pytest.mark.asyncio
async def test_three_day_itinerary_and_reconnect(calm):
    session = await _session()
    text = await answer("Plan a 3 day trip at Kudle Beach for snorkeling", session["session_id"])
    assert "3 day" in text
    plans = await get_store().list_itineraries(session["session_id"])
    assert len(plans) == 1
    assert plans[0]["days_count"] == 3
    assert plans[0]["destination"] == "Kudle Beach"

    reopened = FileStore(str(ROOT))
    again = await reopened.list_itineraries(session["session_id"])
    turns = await reopened.recent(session["session_id"], 8)
    assert again[0]["id"] == plans[0]["id"]
    assert any(turn["role"] == "user" and "Kudle" in turn["content"] for turn in turns)


@pytest.mark.asyncio
async def test_follow_up_uses_the_same_beach(calm):
    session = await _session()
    await answer("Is Kudle Beach safe for a swim?", session["session_id"])
    text = await answer("Is it safe for kids?", session["session_id"])
    assert "Kudle Beach" in text
    assert "kids" in text


@pytest.mark.asyncio
async def test_register_beach_for_monitoring(calm):
    session = await _session()
    await answer("Please monitor Kudle Beach", session["session_id"])
    watches = await get_store().list_watches()
    mine = [item for item in watches if item["session_id"] == session["session_id"]]
    assert mine and mine[0]["beach_id"] == "ka_003"


@pytest.mark.asyncio
async def test_forecast_change_threshold_updates_itinerary_once(calm, monkeypatch):
    session = await _session()
    await answer("Plan a 3 day trip at Kudle Beach for snorkeling", session["session_id"])
    plans = await get_store().list_itineraries(session["session_id"])
    plan = plans[0]
    await get_store().save_baseline("ka_003", 0.4, {"source": "test"})

    async def rough(*args, **kwargs):
        return marine(3.2)

    async def same_weather(*args, **kwargs):
        return weather()

    events = await watch_once(fetch_marine=rough, fetch_weather=same_weather)
    alerts = [event for event in events if event["type"] == "marine_alert" and event["session_id"] == session["session_id"]]
    proposals = [event for event in events if event["type"] == "itinerary_proposal" and event["session_id"] == session["session_id"]]
    assert alerts
    assert proposals
    assert alerts[0]["beach_name"] == "Kudle Beach"
    assert "forecast" in alerts[0]["message"].lower()

    updated = await get_store().get_itinerary(plan["id"])
    assert updated["status"] == "proposal_pending"
    assert updated["pending_proposal"]["affected_item_ids"]
    assert any(item["status"] == "scheduled" for day in updated["days"] for item in day["items"])
    original = next(version for version in updated["versions"] if version["reason"] == "original")
    assert original["days"]

    again = await watch_once(fetch_marine=rough, fetch_weather=same_weather)
    repeat = [event for event in again if event["type"] in ("marine_alert", "itinerary_proposal") and event["session_id"] == session["session_id"]]
    assert repeat == []

    from routers.itinerary import accept_itinerary_proposal
    accepted = await accept_itinerary_proposal(plan["id"])
    assert accepted["applied"] is True
    revised = await get_store().get_itinerary(plan["id"])
    assert revised["pending_proposal"] is None
    assert revised["status"] in ("rescheduled", "emergency_pivoted")
    assert revised["mutations"]


@pytest.mark.asyncio
async def test_websocket_event_stays_on_the_owning_session():
    class Stub:
        def __init__(self):
            self.sent = []

        async def send_text(self, text):
            self.sent.append(text)

    owner, other = Stub(), Stub()
    manager._connections["owner-session"] = owner
    manager._connections["other-session"] = other
    try:
        await manager.send_to("owner-session", {
            "type": "marine_alert",
            "session_id": "owner-session",
            "beach_name": "Kudle Beach",
            "message": "Warden alert at Kudle Beach",
        })
    finally:
        manager._connections.pop("owner-session", None)
        manager._connections.pop("other-session", None)
    assert owner.sent and not other.sent
    payload = json.loads(owner.sent[0])
    assert payload["type"] == "marine_alert"
    assert payload["beach_name"] == "Kudle Beach"
    assert payload["message"]


def test_http_session_cannot_read_another_itinerary(calm):
    from main import app

    with TestClient(app) as client:
        owner = client.post("/api/sessions").json()
        stranger = client.post("/api/sessions").json()
        created = client.post(
            "/api/itinerary",
            headers={"X-Session-Id": owner["session_id"], "X-Session-Token": owner["token"]},
            json={"title": "Kudle", "destination": "Kudle Beach", "days": 3, "interests": ["snorkeling"]},
        )
        assert created.status_code == 200
        itinerary_id = created.json()["id"]
        denied = client.get(
            f"/api/itinerary/{itinerary_id}",
            headers={"X-Session-Id": stranger["session_id"], "X-Session-Token": stranger["token"]},
        )
        assert denied.status_code == 403
        missing = client.get(f"/api/itinerary/{itinerary_id}")
        assert missing.status_code == 401

        with client.websocket_connect(
            f"/ws/alerts/{owner['session_id']}?token={owner['token']}"
        ) as socket:
            hello = socket.receive_json()
            assert hello["type"] == "connected"
            assert hello["session_id"] == owner["session_id"]

        with pytest.raises(Exception):
            with client.websocket_connect(
                f"/ws/alerts/{owner['session_id']}?token=this-token-is-long-enough-but-wrong"
            ) as socket:
                socket.receive_json()


def test_health_and_catalog_do_not_invent_scores():
    from main import app

    with TestClient(app) as client:
        assert client.get("/health").json()["status"] == "ok"
        ready = client.get("/api/ready").json()
        assert ready["persistence"] == "file"
        beaches = client.get("/api/beaches?state=Karnataka").json()
        assert beaches["source"] == "catalog"
        assert all(row["suitability_score"] is None for row in beaches["beaches"])


@pytest.mark.asyncio
async def test_postgres_roundtrip_when_available():
    import asyncpg

    from config import get_settings
    from persistence.store import PostgresStore

    try:
        connection = await asyncpg.connect(get_settings().database_url)
    except Exception:
        pytest.skip("Postgres is not running")
    await connection.close()
    pool = await asyncpg.create_pool(get_settings().database_url, min_size=1, max_size=2)
    store = PostgresStore(pool)
    session_id = None
    try:
        await store.migrate()
        created = await store.create_session()
        session_id = created["session_id"]
        assert await store.session_ok(session_id, created["token"])
        assert await store.session_ok(session_id, "wrong-token-value") is False
        await store.remember(session_id, "user", "Is Kudle Beach safe?", {"focus": {"id": "ka_003", "name": "Kudle Beach"}})
        reopened = PostgresStore(pool)
        turns = await reopened.recent(session_id, 5)
        assert turns[0]["content"].startswith("Is Kudle")
        saved = await store.save_itinerary({
            "id": f"it-{session_id[:8]}",
            "user_id": session_id,
            "session_id": session_id,
            "title": "3 days",
            "destination": "Kudle Beach",
            "status": "active",
            "days": [],
            "days_count": 3,
            "mutations": [],
            "last_hazard_sig": None,
        })
        assert (await reopened.get_itinerary(saved["id"]))["destination"] == "Kudle Beach"
        assert await store.record_alert(session_id, "ka_003", "DANGER:20:3.2", "DANGER", "once", 20)
        assert await store.record_alert(session_id, "ka_003", "DANGER:20:3.2", "DANGER", "once", 20) is False
    finally:
        if session_id:
            async with pool.acquire() as conn:
                await conn.execute("DELETE FROM alerts WHERE session_id = $1", session_id)
                await conn.execute("DELETE FROM watches WHERE session_id = $1", session_id)
                await conn.execute("DELETE FROM itineraries WHERE session_id = $1", session_id)
                await conn.execute("DELETE FROM agent_runs WHERE session_id = $1", session_id)
                await conn.execute("DELETE FROM messages WHERE session_id = $1", session_id)
                await conn.execute("DELETE FROM sessions WHERE id = $1", session_id)
        await pool.close()
