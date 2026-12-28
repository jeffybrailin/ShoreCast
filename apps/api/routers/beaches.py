from fastapi import APIRouter, Query
from services.open_meteo import get_marine_data, get_weather_data
from services.incois import get_incois_alerts
from services.overpass import query_amenities, query_tourist_attractions
from data.beaches_india import BEACHES as MASTER_BEACHES, get_beach_by_id
from services.windows import build_live_report
import asyncio, logging
from typing import Optional

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["beaches"])

def _catalog_row(beach: dict) -> dict:
    return {
        "id": beach["id"],
        "name": beach["name"],
        "state": beach["state"],
        "lat": beach["lat"],
        "lon": beach["lon"],
        "suitability_score": None,
        "score_note": "Catalog entry. Live forecast score is GET /api/live/{id}.",
    }


@router.get("/beaches")
async def list_beaches(
    lat: Optional[float] = Query(None, ge=-90, le=90),
    lon: Optional[float] = Query(None, ge=-180, le=180),
    radius_km: float = Query(500, ge=1, le=2000),
    min_score: float = Query(0, ge=0, le=100),
    state: Optional[str] = Query(None, max_length=80),
):
    # The catalog ids (ka_003) are the app's beaches. The PostGIS seed uses
    # different UUIDs and a static score, so it is not the live list.
    del lat, lon, radius_km, min_score
    rows = MASTER_BEACHES
    if state:
        rows = [beach for beach in rows if state.lower() in beach["state"].lower()]
    beaches = [_catalog_row(beach) for beach in rows]
    return {"beaches": beaches, "source": "catalog", "total": len(beaches)}


@router.get("/live/{beach_id}")
async def live_beach(beach_id: str, persona: str = Query("swim", pattern="^(swim|kids|surf|snorkel)$")):
    if not get_beach_by_id(beach_id):
        return {"available": False, "error": "Beach not found", "score": None}
    beach = get_beach_by_id(beach_id)
    marine, weather = await asyncio.gather(
        get_marine_data(beach["lat"], beach["lon"], days=2),
        get_weather_data(beach["lat"], beach["lon"], days=2),
    )
    return build_live_report(beach, marine, weather, persona)


@router.get("/compare")
async def compare_beaches(
    ids: str = Query(..., min_length=2, max_length=80),
    persona: str = Query("swim", pattern="^(swim|kids|surf|snorkel|family|relax|photo|sightsee)$"),
):
    """Live forecast comparison for up to four catalog beaches. One fetch per beach."""
    if persona in ("family", "relax", "photo", "sightsee"):
        persona = "kids" if persona == "family" else "swim"
    chosen = []
    seen = set()
    for raw in ids.split(","):
        beach_id = raw.strip()
        if not beach_id or beach_id in seen:
            continue
        beach = get_beach_by_id(beach_id)
        if not beach:
            continue
        seen.add(beach_id)
        chosen.append(beach)
        if len(chosen) == 4:
            break
    if not chosen:
        return {"persona": persona, "beaches": [], "error": "Choose up to four beaches from the catalog."}

    async def one(beach: dict) -> dict:
        marine, weather = await asyncio.gather(
            get_marine_data(beach["lat"], beach["lon"], days=2),
            get_weather_data(beach["lat"], beach["lon"], days=2),
        )
        report = build_live_report(beach, marine, weather, persona)
        return {
            "id": beach["id"],
            "name": beach["name"],
            "state": beach["state"],
            "lat": beach["lat"],
            "lon": beach["lon"],
            "available": report.get("available"),
            "score": report.get("score"),
            "now": report.get("now"),
            "quality": report.get("quality"),
            "windows": (report.get("windows") or [])[:3],
            "official_advisories": report.get("official_advisories") or [],
            "error": report.get("error"),
        }

    rows = await asyncio.gather(*(one(beach) for beach in chosen))
    return {"persona": persona, "beaches": list(rows), "limit": 4}


@router.get("/beaches/{beach_id}")
async def get_beach_detail(beach_id: str):
    master = get_beach_by_id(beach_id)
    if not master:
        return {"available": False, "error": "Beach not found", "score": None}
    beach = {
        "id": master["id"], "name": master["name"], "state": master["state"],
        "description": master["description"], "lat": master["lat"], "lon": master["lon"],
        "tags": master["tags"], "best_season": master["best_season"],
        "suitability_score": None,
    }
    lat, lon = beach["lat"], beach["lon"]

    # Fetch live data + nearby places concurrently
    marine, weather, alerts, hotels, restaurants, attractions = await asyncio.gather(
        get_marine_data(lat, lon),
        get_weather_data(lat, lon),
        get_incois_alerts(lat, lon),
        query_amenities(lat, lon, "hotel", radius_m=5000),
        query_amenities(lat, lon, "restaurant", radius_m=3000),
        query_tourist_attractions(lat, lon, radius_m=10000),
        return_exceptions=True
    )

    report = build_live_report(
        beach,
        marine if not isinstance(marine, Exception) else {"ok": False, "error": "marine failed"},
        weather if not isinstance(weather, Exception) else {"ok": False, "error": "weather failed"},
        "swim",
    )
    official = alerts if not isinstance(alerts, Exception) else []

    return {
        **beach,
        "suitability_score": None,
        "live_suitability": report.get("score"),
        "live_report": report,
        "marine_data": (marine or {}).get("daily", {}) if not isinstance(marine, Exception) else {},
        "weather_data": (weather or {}).get("daily", {}) if not isinstance(weather, Exception) else {},
        "alerts": official,
        "official_advisories": official,
        "nearby": {
            "hotels": (hotels or [])[:8] if not isinstance(hotels, Exception) else [],
            "restaurants": (restaurants or [])[:8] if not isinstance(restaurants, Exception) else [],
            "attractions": (attractions or [])[:10] if not isinstance(attractions, Exception) else [],
        },
    }


@router.get("/beaches/search/{query}")
async def search_beaches(query: str):
    """Search beaches by name across the catalog. Results are not live scores."""
    q = query.lower()[:80]
    results = []
    for beach in MASTER_BEACHES:
        if q in beach["name"].lower() or q in beach["state"].lower() or q in beach.get("region", "").lower():
            results.append(_catalog_row(beach))
    return {"results": results[:20], "total": len(results)}


@router.get("/health")
async def health_check():
    return {"status": "ok", "service": "shorecast-api", "beach_count": len(MASTER_BEACHES)}


async def _database_ready(pool) -> bool:
    if pool is None:
        return False
    try:
        # Check connectivity and the operational schema without reading user data.
        await asyncio.wait_for(pool.execute(
            "SELECT session_id, signature FROM alerts LIMIT 0"
        ), timeout=2)
        return True
    except Exception:
        return False


@router.get("/ready")
async def ready_check():
    from cache.redis_client import get_redis
    from cache.sentinel_heartbeat import external_worker_status
    from config import get_settings
    from db.connection import get_pool
    from persistence.store import get_store
    from agents.sentinel import worker_status

    settings = get_settings()
    store = get_store()
    reasons = []
    database = await _database_ready(get_pool())
    if settings.app_env == "production" and store.kind == "postgres" and not database:
        reasons.append("operational database unavailable")
    if settings.app_env == "production" and store.kind != "postgres":
        reasons.append("postgres persistence is required in production")
    if settings.app_env == "production" and settings.jwt_secret in ("", "shorecast_dev_secret"):
        reasons.append("JWT_SECRET is still the development default")
    body = {
        "status": "ready" if not reasons else "degraded",
        "persistence": store.kind,
        "database": database,
        "redis": get_redis() is not None,
        "worker": "embedded" if settings.sentinel_embedded else "external",
        "worker_heartbeat": (worker_status() if settings.sentinel_embedded else
                             await external_worker_status(settings.sentinel_interval_seconds)),
        "reasons": reasons,
    }
    if reasons and settings.app_env == "production":
        from fastapi.responses import JSONResponse
        return JSONResponse(body, status_code=503)
    return body