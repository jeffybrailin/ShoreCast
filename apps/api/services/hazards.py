"""Public hazard feeds. GDACS RSS is free and needs no key. Missing feeds return nothing."""
import logging
import math
import re
import time
import httpx

logger = logging.getLogger(__name__)

GDACS_RSS = "https://www.gdacs.org/xml/rss.xml"
_cache: dict[str, tuple[float, list]] = {}


def _remember(key: str, value: list, ttl: int) -> list:
    _cache[key] = (time.time() + ttl, value)
    return value


def _recall(key: str):
    hit = _cache.get(key)
    if not hit:
        return None
    if time.time() > hit[0]:
        _cache.pop(key, None)
        return None
    return hit[1]


def _tag(block: str, name: str) -> str:
    match = re.search(rf"<{name}[^>]*>(.*?)</{name}>", block, re.S | re.I)
    if not match:
        return ""
    return re.sub(r"<[^>]+>", "", match.group(1)).strip()


def _severity(level: str, title: str) -> str:
    text = f"{level} {title}".lower()
    if "red" in text or "tsunami" in text:
        return "CRITICAL"
    if "orange" in text:
        return "HIGH"
    if "green" in text:
        return "LOW"
    return "MEDIUM"


async def get_gdacs_alerts() -> list[dict]:
    cached = _recall("gdacs")
    if cached is not None:
        return cached
    try:
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
            resp = await client.get(GDACS_RSS, headers={"User-Agent": "Shorecast/2.0"})
            resp.raise_for_status()
            text = resp.text
    except Exception as exc:
        logger.warning("GDACS feed unavailable: %s", exc)
        return _remember("gdacs", [], 300)

    alerts = []
    for block in re.findall(r"<item>(.*?)</item>", text, re.S | re.I):
        title = _tag(block, "title")
        point = re.search(r"<georss:point>\s*([-\d.]+)\s+([-\d.]+)\s*</georss:point>", block, re.I)
        if not point or not title:
            continue
        lat, lon = float(point.group(1)), float(point.group(2))
        if not (5 <= lat <= 37 and 65 <= lon <= 98):
            continue
        level = _tag(block, "gdacs:alertlevel")
        severity = _severity(level, title)
        if severity == "LOW":
            continue
        alerts.append({
            "source": "GDACS",
            "severity": severity,
            "message": title,
            "lat": lat,
            "lon": lon,
        })
    return _remember("gdacs", alerts[:12], 1800)


def alerts_near(alerts: list[dict], lat: float, lon: float, km: float = 600) -> list[dict]:
    near = []
    for alert in alerts:
        alat, alon = alert.get("lat"), alert.get("lon")
        if alat is None or alon is None:
            continue
        # Equirectangular distance is enough for a coastal filter.
        mean_lat = math.radians((lat + alat) / 2)
        dx = math.radians(alon - lon) * math.cos(mean_lat)
        dy = math.radians(alat - lat)
        dist = 6371 * math.sqrt(dx * dx + dy * dy)
        if dist <= km:
            near.append({**alert, "distance_km": round(dist, 0)})
    near.sort(key=lambda item: item["distance_km"])
    return near
