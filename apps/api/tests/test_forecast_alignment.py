from datetime import datetime, timedelta

import pytest

from services.clock import india_zone
from services.windows import build_live_report
from tests.forecasts import marine, weather


BEACH = {"id": "tn_001", "name": "Marina Beach", "state": "Tamil Nadu"}


def reports():
    hour = datetime.now(india_zone()).replace(minute=0, second=0, microsecond=0)
    stamps = [(hour + timedelta(hours=i)).isoformat() for i in range(8)]
    sea, sky = marine(count=8), weather(count=8)
    sea["hourly"]["time"] = stamps
    sky["hourly"]["time"] = stamps
    sea["_fetched_at"] = sky["_fetched_at"] = hour.isoformat()
    return sea, sky


@pytest.mark.parametrize("persona", ["swim", "kids", "snorkel", "surf"])
def test_wrong_model_hour_does_not_borrow_another_hours_weather(persona):
    sea, sky = reports()
    sea["hourly"]["wave_height"] = [0.85 if persona == "surf" else 0.45] * 8
    sea["hourly"]["wave_direction"] = [270] * 8
    # Missing the current weather hour: row zero is from the next hour instead.
    sky["hourly"]["time"] = sky["hourly"]["time"][1:]
    forecast = build_live_report(BEACH, sea, sky, persona)

    assert forecast["now"]["wind_speed_kmh"] is None
    assert all(forecast["now"][key] is None for key in ("uv_index", "temperature_c"))
    assert forecast["now"]["status"] == "caution"
    assert forecast["hours"][1]["status"] == "open"
    assert "precipitation" in forecast["quality"]["missing"]


def test_offset_aware_and_local_india_hours_align():
    sea, sky = reports()
    sky["hourly"]["time"] = [stamp[:16] for stamp in sky["hourly"]["time"]]
    forecast = build_live_report(BEACH, sea, sky)
    assert forecast["now"]["wind_speed_kmh"] == 8.0
    assert forecast["now"]["status"] == "open"


def test_non_finite_measurements_fail_closed_instead_of_entering_json():
    sea, sky = reports()
    sea["hourly"]["wave_height"][0] = float("nan")
    assert build_live_report(BEACH, sea, sky)["available"] is False

    sea, sky = reports()
    sky["hourly"]["wind_speed_10m"][0] = float("inf")
    forecast = build_live_report(BEACH, sea, sky)
    assert forecast["now"]["wind_speed_kmh"] is None
    assert forecast["now"]["status"] == "caution"


def test_known_heavy_rain_still_blocks_an_hour_without_other_weather_inputs():
    sea, sky = reports()
    sky["hourly"]["precipitation"][0] = 9.0
    sky["hourly"]["uv_index"][0] = None
    assert build_live_report(BEACH, sea, sky)["now"]["status"] == "closed"
