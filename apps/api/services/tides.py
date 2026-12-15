"""Tide window estimation using Open-Meteo Marine API."""
import httpx, logging

logger = logging.getLogger(__name__)
MARINE_URL = "https://marine-api.open-meteo.com/v1/marine"

def _activity_for_height(h: float) -> list[str]:
    if h < 0.5: return ["tide_pooling", "sea_cave_exploration", "snorkeling", "sandbar_crossing"]
    if h < 1.0: return ["snorkeling", "swimming", "kayaking"]
    if h < 1.5: return ["swimming", "surfing", "beach_walking"]
    return ["surfing", "beach_walking"]

def _find_local_minima(values: list[float], times: list[str]) -> list[dict]:
    minima = []
    for i in range(1, len(values) - 1):
        if values[i] < values[i-1] and values[i] < values[i+1]:
            minima.append({"utc": times[i], "height_m": round(values[i], 2)})
    return minima

async def get_tide_windows(lat: float, lon: float, days: int = 3) -> list[dict]:
    """Model sea-level lows from Open-Meteo. Not a port tide table."""
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(MARINE_URL, params={
                "latitude": lat, "longitude": lon,
                "hourly": "sea_level_height_msl",
                "forecast_days": days,
                "timezone": "Asia/Kolkata",
            })
            resp.raise_for_status()
            data = resp.json()
            heights = data.get("hourly", {}).get("sea_level_height_msl") or []
            times = data.get("hourly", {}).get("time") or []
            usable = [h if isinstance(h, (int, float)) else None for h in heights]
            if not any(h is not None for h in usable):
                return []
            filled = [h if h is not None else 0.0 for h in usable]
            minima = _find_local_minima(filled, times)
            return [
                {
                    "time_ist": m["utc"],
                    "height_m": m["height_m"],
                    "safe_window_hours": 2.0,
                    "recommended_activities": _activity_for_height(abs(m["height_m"])),
                    "type": "MODEL_SEA_LEVEL_LOW",
                    "note": "Open-Meteo sea level relative to the model mean, not an Indian port tide prediction.",
                }
                for m in minima
            ]
    except Exception as e:
        logger.warning(f"Sea level API failed: {e}")
        return []
