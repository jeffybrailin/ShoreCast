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
