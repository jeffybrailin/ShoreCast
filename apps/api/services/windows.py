"""Hourly coastal windows from Open-Meteo. Shared by the crew and the live beach API."""
from datetime import datetime, timezone

WEST_FACING = {
    "Maharashtra", "Goa", "Kerala", "Karnataka", "Gujarat",
    "Lakshadweep", "Daman and Diu", "Diu", "Daman",
}

PERSONA_WAVE = {"kids": 1.7, "snorkel": 1.35, "swim": 1.0, "surf": 0.8}


def facing_for(state: str) -> int:
    if state and "Andaman" in state:
        return 230
    if state in WEST_FACING:
        return 270
    return 90


def _angle_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360
    return min(d, 360 - d)


def is_onshore(wave_direction, facing: int):
    if wave_direction is None:
        return None
    # Open-Meteo direction is where the waves come FROM.
    # A west-facing beach is onshore when waves come from the west.
    return _angle_diff(float(wave_direction), facing) < 70


def _reading_index(hours: list[dict]) -> tuple[int, bool]:
    """Latest hour at or before the India clock. Do not treat midnight as the present."""
    from services.clock import as_india, india_zone

    if not hours:
        return 0, False
    zone = india_zone()
    clock = datetime.now(zone)
    chosen = None
    chosen_stamp = None
    for i, hour in enumerate(hours):
        try:
            stamp = as_india(datetime.fromisoformat(hour["iso"]), zone)
        except (TypeError, ValueError, KeyError):
            continue
        if stamp <= clock and (chosen_stamp is None or stamp > chosen_stamp):
            chosen = i
            chosen_stamp = stamp
    if chosen is None:
        try:
            first = as_india(datetime.fromisoformat(hours[0]["iso"]), zone)
            return 0, abs((first - clock).total_seconds()) <= 90 * 60
        except (TypeError, ValueError, KeyError):
            return 0, False
    return chosen, (clock - chosen_stamp).total_seconds() <= 90 * 60


def _num(value, default=None):
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _label(ts: str) -> str:
    try:
        return datetime.fromisoformat(ts).strftime("%a %H:%M")
    except ValueError:
        return ts


def _hour_status(wave, period, uv, wind, precip, persona: str, onshore):
    if precip is not None and precip >= 4:
        return "closed", "heavy rain"

    if persona == "surf":
        if wave is None:
            return "caution", "no wave reading"
        period = period or 0
        wind = wind or 0
        if 0.8 <= wave <= 2.6 and period >= 7 and wind < 40:
            side = "offshore" if onshore is False else "onshore" if onshore else "wind unknown"
            status = "open" if onshore is False else "caution"
            return status, f"{wave:.1f}m · {period:.0f}s · {side}"
        return "closed", f"surf window missed ({wave:.1f}m)"

    limits = {"kids": (0.6, 6, 20), "snorkel": (0.8, 8, 22), "swim": (1.3, 9, 35)}
    max_wave, max_uv, max_wind = limits.get(persona, limits["swim"])
    reasons = []
    hard = False
    soft = False
    if wave is not None and wave > max_wave:
        hard = wave > max_wave * 1.35
        soft = not hard
        reasons.append(f"waves {wave:.1f}m")
    if uv is not None and uv > max_uv:
        soft = True
        reasons.append(f"UV {uv:.0f}")
    if wind is not None and wind > max_wind:
        soft = True
        reasons.append(f"wind {wind:.0f} km/h")
    if onshore and wave is not None and wave >= 1.1:
        soft = True
        reasons.append("onshore swell")
    detail = ", ".join(reasons)
    if hard:
        return "closed", detail or "unsafe"
    if soft:
        return "caution", detail or "take care"
    if wave is None:
        return "caution", "waiting on a marine reading"
    uv_bit = f" · UV {uv:.0f}" if uv is not None else ""
    return "open", f"wave {wave:.1f}m{uv_bit}"


def _group(hours: list[dict]) -> list[dict]:
    groups = []
    for hour in hours:
        prev = groups[-1] if groups else None
        contiguous = False
        if prev:
            try:
                a = datetime.fromisoformat(prev["end_iso"])
                b = datetime.fromisoformat(hour["iso"])
                contiguous = abs((b - a).total_seconds()) <= 3600 * 1.5
            except ValueError:
                contiguous = False
        if prev and prev["status"] == hour["status"] and contiguous and prev["hours"] < 6:
            prev["end"] = hour["label"]
            prev["end_iso"] = hour["iso"]
            prev["hours"] += 1
        else:
            groups.append({
                "start": hour["label"],
                "end": hour["label"],
                "start_iso": hour["iso"],
                "end_iso": hour["iso"],
                "status": hour["status"],
                "reason": hour["reason"],
                "hours": 1,
            })
    useful = [g for g in groups if g["status"] != "closed"]
    chosen = useful[:6] if useful else groups[:4]
    for group in chosen:
        group.pop("end_iso", None)
        group.pop("start_iso", None)
    return chosen


def _forecast_ok(marine: dict) -> bool:
    if not isinstance(marine, dict) or marine.get("_mock") or marine.get("ok") is False:
        return False
    hourly = marine.get("hourly") or {}
    times = hourly.get("time") or []
    waves = hourly.get("wave_height") or []
    if not isinstance(times, list) or not isinstance(waves, list):
        return False
    if len(times) < 6 or len(waves) < 6:
        return False
    numbers = [value for value in waves[:24] if isinstance(value, (int, float)) and not isinstance(value, bool)]
    return len(numbers) >= 4


def _empty_now() -> dict:
    return {
        "time": None,
        "status": "unknown",
        "reason": "no forecast",
        "wave_height_m": None,
        "wave_period_s": None,
        "wave_direction_deg": None,
        "swell_height_m": None,
        "current_mps": None,
        "sea_level_m": None,
        "uv_index": None,
        "temperature_c": None,
        "wind_speed_kmh": None,
        "wind_gusts_kmh": None,
        "wind_direction_deg": None,
        "onshore": None,
    }


OFFICIAL_LINKS = [
    {"name": "INCOIS", "url": "https://incois.gov.in/"},
    {"name": "India Meteorological Department", "url": "https://mausam.imd.gov.in/"},
]


def _freshness(fetched_at: str | None, stale: bool, available: bool, partial: bool) -> str:
    if not available:
        return "UNAVAILABLE"
    if stale:
        return "STALE"
    if not fetched_at:
        return "PARTIAL" if partial else "AGING"
    try:
        stamp = datetime.fromisoformat(fetched_at)
    except ValueError:
        return "AGING"
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    age = (datetime.now(timezone.utc) - stamp).total_seconds()
    if age > 6 * 3600:
        return "STALE"
    if partial:
        return "PARTIAL"
    if age > 20 * 60:
        return "AGING"
    return "CURRENT"


def _quality(report: dict, beach: dict) -> dict:
    score = report.get("score") or {}
    missing = list(score.get("missing") or [])
    hours = report.get("hours") or []
    status = _freshness(
        report.get("fetched_at"),
        bool(report.get("stale")),
        bool(report.get("available")),
        bool(missing),
    )
    return {
        "provider": report.get("source") or "unavailable",
        "retrieved_at": report.get("fetched_at"),
        "valid_time": hours[0]["iso"] if hours else None,
        "units": {"wave": "m", "period": "s", "wind": "km/h", "uv": "index", "sea_level": "m model"},
        "coordinates": {"lat": beach.get("lat"), "lon": beach.get("lon")},
        "horizon_hours": len(hours),
        "freshness": status,
        "status": status,
        "availability": "available" if report.get("available") else "unavailable",
        "missing": missing,
        "official_advisory": "unavailable",
        "official_links": OFFICIAL_LINKS,
        "limitations": [
            "This is a forecast-derived suitability reading, not a certified safety clearance.",
            "A missing official advisory does not mean the water is clear.",
            "Model sea level is not an observed port tide.",
            "Wind changes the hourly window. It is not a term in the numeric composite.",
            "No hour is extrapolated past the provider horizon.",
        ],
    }


def _finish(report: dict, beach: dict) -> dict:
    report["quality"] = _quality(report, beach)
    report["official_links"] = OFFICIAL_LINKS
    return report


def _unavailable_report(beach: dict, marine: dict, weather: dict, persona: str, reason: str) -> dict:
    marine = marine or {}
    weather = weather or {}
    report = {
        "available": False,
        "beach_id": beach.get("id"),
        "name": beach.get("name"),
        "state": beach.get("state"),
        "persona": persona,
        "facing_deg": facing_for(beach.get("state", "")),
        "score": None,
        "score_basis": None,
        "recommendation": None,
        "official_advisories": [],
        "advisories": [],
        "now": _empty_now(),
        "windows": [],
        "sea_level_lows": [],
        "source": "unavailable",
        "fetched_at": marine.get("_fetched_at") or weather.get("_fetched_at"),
        "stale": bool(marine.get("_stale") or weather.get("_stale")),
        "error": reason,
        "hours": [],
        "official_links": OFFICIAL_LINKS,
    }
    return _finish(report, beach)


def build_live_report(beach: dict, marine: dict, weather: dict, persona: str = "swim") -> dict:
    from services.suitability import FORECAST_LABELS, score_present_readings

    persona = persona if persona in PERSONA_WAVE else "swim"
    facing = facing_for(beach.get("state", ""))
    marine = marine or {}
    weather = weather or {}
    if not _forecast_ok(marine):
        reason = marine.get("error") or "Marine forecast missing or malformed. No safety score was calculated."
        return _unavailable_report(beach, marine, weather, persona, reason)
    marine_h = marine.get("hourly") or {}
    weather_h = weather.get("hourly") or {}
    times = marine_h.get("time") or weather_h.get("time") or []
    weather_index = {t: i for i, t in enumerate(weather_h.get("time") or [])}

    hours = []
    sea_points = []
    for i, ts in enumerate(times[:48]):
        wi = weather_index.get(ts, i if i < len(weather_h.get("time") or []) else None)

        def pick(bucket, key, idx):
            arr = bucket.get(key) or []
            if idx is None or idx >= len(arr):
                return None
            return _num(arr[idx])

        wave = pick(marine_h, "wave_height", i)
        period = pick(marine_h, "wave_period", i)
        direction = pick(marine_h, "wave_direction", i)
        sea = pick(marine_h, "sea_level_height_msl", i)
        uv = pick(weather_h, "uv_index", wi)
        wind = pick(weather_h, "wind_speed_10m", wi)
        wind_dir = pick(weather_h, "wind_direction_10m", wi)
        precip = pick(weather_h, "precipitation", wi)
        temp = pick(weather_h, "temperature_2m", wi)
        shore = is_onshore(direction, facing)
        status, reason = _hour_status(wave, period, uv, wind, precip, persona, shore)
        hours.append({
            "iso": ts,
            "label": _label(ts),
            "status": status,
            "reason": reason,
            "wave_height_m": None if wave is None else round(wave, 2),
            "wave_period_s": None if period is None else round(period, 1),
            "wind_speed_kmh": None if wind is None else round(wind, 1),
            "uv_index": None if uv is None else round(uv, 1),
            "sea_level_m": None if sea is None else round(sea, 2),
            "temperature_c": None if temp is None else round(temp, 1),
        })
        if sea is not None:
            sea_points.append({"time": _label(ts), "iso": ts, "height_m": round(sea, 2)})

    now_i, clock_aligned = _reading_index(hours)
    now = hours[now_i] if hours else None
    weather_at = weather_index.get(times[now_i], now_i) if times and now_i < len(times) else now_i

    def at(bucket, key, idx):
        arr = bucket.get(key) or []
        if idx is None or idx >= len(arr):
            return None
        return _num(arr[idx])

    wave_now = at(marine_h, "wave_height", now_i)
    period_now = at(marine_h, "wave_period", now_i)
    dir_now = at(marine_h, "wave_direction", now_i)
    swell_now = at(marine_h, "swell_wave_height", now_i)
    current_now = at(marine_h, "ocean_current_velocity", now_i)
    sea_now = at(marine_h, "sea_level_height_msl", now_i)
    uv_now = at(weather_h, "uv_index", weather_at)
    temp_now = at(weather_h, "temperature_2m", weather_at)
    wind_now = at(weather_h, "wind_speed_10m", weather_at)
    gust_now = at(weather_h, "wind_gusts_10m", weather_at)
    wind_dir_now = at(weather_h, "wind_direction_10m", weather_at)
    shore_now = is_onshore(dir_now, facing)

    if wave_now is None:
        return _unavailable_report(
            beach, marine, weather, persona,
            "The forecast has no current wave height. No safety score was calculated.",
        )
    wave_for_score = wave_now * PERSONA_WAVE[persona]
    tide_for_score = None if sea_now is None else min(abs(sea_now), 5.0)
    score = score_present_readings(
        wave_height=wave_for_score,
        uv_index=uv_now,
        tide_level=tide_for_score,
        wind_speed=wind_now,
    )
    score["basis"] = "open-meteo-forecast"
    if shore_now and wave_now >= 1.4:
        score["score"] = round(max(0.0, score["score"] - 8), 1)
        if score["score"] >= 75:
            score["category"] = "SAFE"
            score["color"] = "#0ea5e9"
        elif score["score"] >= 50:
            score["category"] = "CAUTION"
            score["color"] = "#f97316"
        elif score["score"] >= 25:
            score["category"] = "DANGER"
            score["color"] = "#dc2626"
        else:
            score["category"] = "CRITICAL"
            score["color"] = "#7c3aed"
    if score["missing"] and score["category"] == "SAFE":
        score["category"] = "PARTIAL"
        score["color"] = "#d97706"
    score["label"] = FORECAST_LABELS.get(score["category"], "forecast reading")

    lows = []
    raw_sea = [_num(v) for v in (marine_h.get("sea_level_height_msl") or [])[:48]]
    sea_times = times[:48]
    for i in range(1, len(raw_sea) - 1):
        if raw_sea[i] is None or raw_sea[i - 1] is None or raw_sea[i + 1] is None:
            continue
        if raw_sea[i] < raw_sea[i - 1] and raw_sea[i] < raw_sea[i + 1]:
            lows.append({"time": _label(sea_times[i]), "height_m": round(raw_sea[i], 2)})

    report = {
        "available": True,
        "beach_id": beach.get("id"),
        "name": beach.get("name"),
        "state": beach.get("state"),
        "persona": persona,
        "facing_deg": facing,
        "score": score,
        "score_basis": "open-meteo-forecast",
        "recommendation": None,
        "official_advisories": [],
        "advisories": [],
        "now": {
            "time": now["label"] if now else None,
            "status": now["status"] if now else "caution",
            "reason": now["reason"] if now else "no hourly forecast",
            "wave_height_m": None if wave_now is None else round(wave_now, 2),
            "wave_period_s": None if period_now is None else round(period_now, 1),
            "wave_direction_deg": None if dir_now is None else round(dir_now),
            "swell_height_m": None if swell_now is None else round(swell_now, 2),
            "current_mps": None if current_now is None else round(current_now, 2),
            "sea_level_m": None if sea_now is None else round(sea_now, 2),
            "uv_index": None if uv_now is None else round(uv_now, 1),
            "temperature_c": None if temp_now is None else round(temp_now, 1),
            "wind_speed_kmh": None if wind_now is None else round(wind_now, 1),
            "wind_gusts_kmh": None if gust_now is None else round(gust_now, 1),
            "wind_direction_deg": None if wind_dir_now is None else round(wind_dir_now),
            "onshore": shore_now,
            "clock_aligned": clock_aligned,
        },
        "windows": _group(hours),
        "hours": hours,
        "sea_level_lows": lows[:4],
        "source": "open-meteo",
        "fetched_at": marine.get("_fetched_at") or weather.get("_fetched_at"),
        "stale": bool(marine.get("_stale") or weather.get("_stale")),
        "error": None,
        "hour_index_checked": now_i,
    }
    return _finish(report, beach)
