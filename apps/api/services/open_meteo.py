"""Open-Meteo marine and weather forecasts.

A failed or malformed response never becomes a safety score. The last good
forecast can be reused for six hours and is marked stale. Older than that,
the caller gets an explicit unavailable payload.
"""
import asyncio
import contextvars
import logging
import time
from datetime import datetime, timezone

import httpx

from cache.redis_client import cache_get, cache_set

logger = logging.getLogger(__name__)
refuse_upstream = contextvars.ContextVar("refuse_upstream", default=False)

OPEN_METEO_MARINE_URL = "https://marine-api.open-meteo.com/v1/marine"
OPEN_METEO_WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
_MEM: dict[str, tuple[float, dict]] = {}
_LAST: dict[str, tuple[float, dict]] = {}
FRESH_TTL = 600
STALE_TTL = 6 * 3600


def _mem_get(key: str):
    hit = _MEM.get(key)
    if not hit:
        return None
    if time.time() > hit[0]:
        _MEM.pop(key, None)
        return None
    return hit[1]


def _remember(key: str, value: dict):
    _MEM[key] = (time.time() + FRESH_TTL, value)
    _LAST[key] = (time.time() + STALE_TTL, value)


def _stale(key: str):
    hit = _LAST.get(key)
    if not hit or time.time() > hit[0]:
        return None
    data = dict(hit[1])
    data["_stale"] = True
    return data


def _numeric_count(values) -> int:
    if not isinstance(values, list):
        return 0
    count = 0
    for value in values[:24]:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            count += 1
    return count


def forecast_usable(data: dict, field: str) -> bool:
    if not isinstance(data, dict) or data.get("_mock"):
        return False
    hourly = data.get("hourly")
    if not isinstance(hourly, dict):
        return False
    times = hourly.get("time")
    series = hourly.get(field)
    if not isinstance(times, list) or not isinstance(series, list):
        return False
    if len(times) < 6 or len(series) < 6:
        return False
    return _numeric_count(series) >= 4


def _stamp(data: dict) -> dict:
    data = dict(data)
    data["ok"] = True
    data["_source"] = "open-meteo"
    data["_fetched_at"] = datetime.now(timezone.utc).isoformat()
    data.pop("_mock", None)
    data.pop("_stale", None)
    return data


def _unavailable(message: str) -> dict:
    return {
        "ok": False,
        "error": message,
        "hourly": {},
        "_source": "unavailable",
        "_fetched_at": None,
    }


async def _get_json(url: str, params: dict) -> dict:
    last_error = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
            if not isinstance(data, dict):
                raise ValueError("forecast body was not an object")
            return data
        except Exception as exc:
            last_error = exc
            logger.warning("Open-Meteo attempt %s failed: %s", attempt + 1, exc)
            if attempt < 2:
                await asyncio.sleep(0.4 * (attempt + 1))
    raise last_error or RuntimeError("Open-Meteo failed")


async def _load(cache_key: str, url: str, params: dict, field: str, label: str) -> dict:
    if refuse_upstream.get():
        return _unavailable(f"{label} forecast unavailable")
    cached = _mem_get(cache_key)
    if cached is None:
        cached = await cache_get(cache_key)
        if cached and forecast_usable(cached, field):
            _remember(cache_key, cached)
    if cached and forecast_usable(cached, field):
        return cached
    try:
        data = _stamp(await _get_json(url, params))
    except Exception as exc:
        logger.error("%s forecast failed: %s", label, exc)
        stale = _stale(cache_key)
        if stale and forecast_usable(stale, field):
            logger.warning("Serving stale %s forecast", label)
            return stale
        return _unavailable(f"{label} forecast unavailable")
    if not forecast_usable(data, field):
        logger.error("%s forecast was malformed", label)
        stale = _stale(cache_key)
        if stale and forecast_usable(stale, field):
            return stale
        return _unavailable(f"{label} forecast was malformed")
    _remember(cache_key, data)
    await cache_set(cache_key, data, ttl=FRESH_TTL)
    return data


async def get_marine_data(lat: float, lon: float, days: int = 3) -> dict:
    days = max(1, min(int(days), 7))
    cache_key = f"marine:{lat:.3f}:{lon:.3f}:{days}"
    return await _load(
        cache_key,
        OPEN_METEO_MARINE_URL,
        {
            "latitude": lat,
            "longitude": lon,
            "hourly": "wave_height,wave_period,wave_direction,swell_wave_height,ocean_current_velocity,sea_level_height_msl",
            "daily": "wave_height_max,wave_period_max",
            "forecast_days": days,
            "timezone": "Asia/Kolkata",
        },
        "wave_height",
        "Marine",
    )


async def get_weather_data(lat: float, lon: float, days: int = 3) -> dict:
    days = max(1, min(int(days), 7))
    cache_key = f"weather:{lat:.3f}:{lon:.3f}:{days}"
    return await _load(
        cache_key,
        OPEN_METEO_WEATHER_URL,
        {
            "latitude": lat,
            "longitude": lon,
            "hourly": "uv_index,temperature_2m,wind_speed_10m,wind_direction_10m,wind_gusts_10m,precipitation",
            "daily": "uv_index_max,temperature_2m_max,wind_speed_10m_max",
            "forecast_days": days,
            "timezone": "Asia/Kolkata",
        },
        "temperature_2m",
        "Weather",
    )
