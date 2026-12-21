import logging

import httpx
import pytest

from agents.crew import parse_intent
from middleware.rate_limit import allow, reset_limits
from services import open_meteo
from services.windows import build_live_report
from tests.forecasts import marine, weather


def test_dispatcher_routes_swim_plan_and_follow_up():
    swim = parse_intent("Is Kudle Beach safe for a swim?")
    assert swim.kind == "safety"
    assert swim.beaches[0]["id"] == "ka_003"
    plan = parse_intent("Plan a 3 day trip at Kudle Beach")
    assert plan.kind == "itinerary"
    assert plan.days == 3
    follow = parse_intent("Is it safe for kids?", {"id": "ka_003", "name": "Kudle Beach"})
    assert follow.follow_up is True
    assert follow.persona == "kids"
    assert follow.beaches[0]["name"] == "Kudle Beach"
    watch = parse_intent("Please monitor Kudle Beach")
    assert watch.kind == "watch"


def test_live_report_uses_real_hours_and_refuses_malformed_input():
    beach = {"id": "ka_003", "name": "Kudle Beach", "state": "Karnataka"}
    report = build_live_report(beach, marine(0.6), weather(), "swim")
    assert report["available"] is True
    assert report["source"] == "open-meteo"
    assert report["fetched_at"]
    assert report["score"]["basis"] == "open-meteo-forecast"
    assert report["official_advisories"] == []
    assert len(report["windows"]) >= 1
    assert report["now"]["wave_height_m"] == 0.6

    broken = build_live_report(beach, {"ok": False, "error": "down", "hourly": {}}, {}, "swim")
    assert broken["available"] is False
    assert broken["score"] is None
    assert "sample" not in str(broken).lower()

    malformed = build_live_report(
        beach,
        {"hourly": {"time": ["x"], "wave_height": ["nope"]}},
        weather(),
        "swim",
    )
    assert malformed["available"] is False
    assert malformed["score"] is None


def test_origins_accept_csv_and_json_lists():
    from config import Settings

    csv = Settings(allowed_origins="http://localhost:3000, http://localhost:3001")
    assert csv.origin_list() == ["http://localhost:3000", "http://localhost:3001"]
    listed = Settings(allowed_origins='["http://localhost:3001"]')
    assert listed.origin_list() == ["http://localhost:3001"]


def test_access_log_redacts_session_tokens():
    from main import RedactQueryTokens

    record = logging.LogRecord(
        "uvicorn.access", logging.INFO, __file__, 1,
        '%s', ("GET /ws/alerts/abc?token=super-secret-value HTTP/1.1",), None,
    )
    assert RedactQueryTokens().filter(record) is True
    message = record.getMessage()
    assert "super-secret" not in message
    assert "token=redacted" in message
    ticket_record = logging.LogRecord(
        "uvicorn.access", logging.INFO, __file__, 1,
        "%s", ("GET /ws/alerts/abc?ticket=super-secret-ticket HTTP/1.1",), None,
    )
    assert RedactQueryTokens().filter(ticket_record) is True
    ticket_message = ticket_record.getMessage()
    assert "super-secret-ticket" not in ticket_message
    assert "ticket=redacted" in ticket_message


def test_rate_limit_closes_the_window():
    reset_limits()
    assert allow("203.0.113.8", 2, now=1_000)
    assert allow("203.0.113.8", 2, now=1_001)
    assert allow("203.0.113.8", 2, now=1_002) is False
    assert allow("203.0.113.8", 2, now=1_061) is True


@pytest.mark.asyncio
async def test_open_meteo_does_not_invent_a_forecast(monkeypatch):
    open_meteo._MEM.clear()
    open_meteo._LAST.clear()

    class Down:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, *args, **kwargs):
            raise httpx.ConnectError("down")

    monkeypatch.setattr(open_meteo.httpx, "AsyncClient", lambda **kwargs: Down())
    data = await open_meteo.get_marine_data(14.52, 74.31, days=1)
    assert data["ok"] is False
    assert data["_source"] == "unavailable"
    assert "_mock" not in data
    assert data["hourly"] == {}


@pytest.mark.asyncio
async def test_refused_upstream_does_not_reuse_a_cached_forecast():
    open_meteo._MEM.clear()
    open_meteo._LAST.clear()
    open_meteo._remember("marine:14.520:74.310:1", {
        "ok": True,
        "hourly": {"time": ["t"] * 6, "wave_height": [0.4] * 6},
    })
    token = open_meteo.refuse_upstream.set(True)
    try:
        refused = await open_meteo.get_marine_data(14.52, 74.31, days=1)
    finally:
        open_meteo.refuse_upstream.reset(token)
        open_meteo._MEM.clear()
        open_meteo._LAST.clear()
    assert refused["ok"] is False
    assert refused["_source"] == "unavailable"
    assert "score" not in refused


def test_missing_uv_is_not_scored_as_calm_weather():
    from datetime import datetime, timezone

    beach = {"id": "ka_003", "name": "Kudle Beach", "state": "Karnataka", "lat": 14.54, "lon": 74.31}
    sky = weather()
    sky["hourly"]["uv_index"] = [None] * 12
    fresh = datetime.now(timezone.utc).isoformat()
    sea = marine(0.6)
    sea["_fetched_at"] = fresh
    sky["_fetched_at"] = fresh
    report = build_live_report(beach, sea, sky, "swim")
    assert report["available"] is True
    assert report["score"]["components"]["uv_index"] is None
    assert "uv" in report["score"]["missing"]
    assert report["score"]["category"] != "SAFE"
    assert report["quality"]["status"] == "PARTIAL"
    assert report["hours"]


def test_tomorrow_hours_survive_a_missing_zone_database():
    from datetime import datetime, timedelta

    from agents.crew import _render, _tomorrow_hours
    from services.clock import india_zone

    zone = india_zone()
    tomorrow = (datetime.now(zone) + timedelta(days=1)).replace(hour=8, minute=0, second=0, microsecond=0)
    today = datetime.now(zone).replace(hour=8, minute=0, second=0, microsecond=0)
    hours = [
        {"iso": today.isoformat(), "label": "today", "status": "open", "reason": "today"},
        {"iso": tomorrow.isoformat(), "label": "tomorrow morning", "status": "open", "reason": "wave 0.9m"},
    ]
    assert [hour["label"] for hour in _tomorrow_hours(hours)] == ["tomorrow morning"]
    intent = parse_intent("Is Marina Beach suitable for swimming tomorrow morning?")
    report = {
        "name": "Marina Beach",
        "state": "Tamil Nadu",
        "available": True,
        "persona": "swim",
        "source": "open-meteo",
        "fetched_at": today.isoformat(),
        "stale": False,
        "score": {"label": "favourable forecast", "score": 80, "category": "SAFE", "missing": []},
        "now": {"wave_height_m": 0.9, "onshore": False},
        "hours": hours,
        "windows": [],
        "advisories": [],
        "quality": {"status": "CURRENT"},
    }
    text = _render(intent, [report], [{}], {}, None)
    assert "Tomorrow in Asia/Kolkata" in text
    assert "not permission to swim" in text
    assert "SAFE" not in text


def test_live_report_scores_the_clock_hour_not_midnight():
    from datetime import datetime, timedelta

    from services.clock import india_zone

    zone = india_zone()
    clock = datetime.now(zone).replace(minute=0, second=0, microsecond=0)
    start = clock - timedelta(hours=3)
    stamps = [(start + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(8)]
    sea = marine(0.4, count=8)
    sky = weather(count=8)
    sea["hourly"]["time"] = stamps
    sky["hourly"]["time"] = stamps
    sea["hourly"]["wave_height"] = [1.8, 1.8, 1.8, 0.5, 0.5, 0.5, 0.5, 0.5]
    sky["hourly"]["uv_index"] = [0, 0, 0, 6, 6, 6, 6, 6]
    sea["_fetched_at"] = clock.isoformat()
    sky["_fetched_at"] = clock.isoformat()
    beach = {"id": "tn_001", "name": "Marina Beach", "state": "Tamil Nadu", "lat": 13.05, "lon": 80.28}
    report = build_live_report(beach, sea, sky, "swim")
    assert report["hour_index_checked"] == 3
    assert report["now"]["clock_aligned"] is True
    assert report["now"]["wave_height_m"] == 0.5
    assert report["now"]["uv_index"] == 6.0
    assert f"{clock.hour:02d}:00" in report["now"]["time"]


def test_follow_up_keeps_the_beach_and_admits_an_empty_hotel_list():
    from agents.crew import _render

    hotels = parse_intent("Find hotels near that beach.", {"id": "ka_003", "name": "Kudle Beach"})
    assert hotels.kind == "amenities"
    assert hotels.follow_up is True
    assert hotels.beaches[0]["id"] == "ka_003"
    moved = parse_intent("Move the visit to tomorrow.", {"id": "ka_003", "name": "Kudle Beach"})
    assert moved.follow_up is True
    assert moved.beaches[0]["id"] == "ka_003"
    assert moved.when == "tomorrow"
    assert moved.kind != "attractions"
    kids = parse_intent("Is it safe for kids?", {"id": "ka_003", "name": "Kudle Beach"})
    assert kids.follow_up is True
    assert kids.persona == "kids"
    report = {
        "name": "Kudle Beach",
        "state": "Karnataka",
        "available": True,
        "persona": "swim",
        "source": "open-meteo",
        "score": {"label": "favourable forecast", "score": 80, "category": "SAFE", "missing": []},
        "now": {"wave_height_m": 0.5, "onshore": False},
        "hours": [],
        "windows": [],
        "advisories": [],
        "quality": {"status": "CURRENT"},
    }
    text = _render(hotels, [report], [{}], {"hotels": []}, None)
    assert "no named hotels" in text.lower()
    assert "invented" in text.lower()


def test_compare_intent_separates_the_two_kovalam_beaches():
    asked = parse_intent("Compare Marina Beach, Elliot's Beach and Kovalam Beach in Chennai for tomorrow morning")
    ids = [beach["id"] for beach in asked.beaches]
    assert "tn_001" in ids
    assert "tn_002" in ids
    assert "tn_003" in ids
    assert "kl_001" not in ids
    assert asked.when == "tomorrow_morning"
    assert asked.kind == "safety"


def test_worker_backoff_grows_and_then_caps():
    from agents.sentinel import next_delay

    assert next_delay(0, 600) == 600
    assert next_delay(1, 600) == 1200
    assert next_delay(8, 600) == 3600


def test_compare_endpoint_returns_one_row_per_beach(monkeypatch):
    from fastapi.testclient import TestClient
    from main import app

    async def marine_fetch(*args, **kwargs):
        return marine(0.7)

    async def weather_fetch(*args, **kwargs):
        return weather()

    monkeypatch.setattr("routers.beaches.get_marine_data", marine_fetch)
    monkeypatch.setattr("routers.beaches.get_weather_data", weather_fetch)
    client = TestClient(app)
    response = client.get("/api/compare?ids=tn_001,tn_002,tn_003,kl_001,tn_001")
    assert response.status_code == 200
    body = response.json()
    assert [row["id"] for row in body["beaches"]] == ["tn_001", "tn_002", "tn_003", "kl_001"]
    assert all(row["quality"]["provider"] == "open-meteo" for row in body["beaches"])
