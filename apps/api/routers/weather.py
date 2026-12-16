from fastapi import APIRouter, Query
from services.open_meteo import get_marine_data, get_weather_data
from services.incois import get_incois_alerts
from services.overpass import query_amenities, query_tourist_attractions
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["weather"])


@router.get("/marine")
async def get_marine(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    days: int = Query(3, ge=1, le=7),
):
    marine = await get_marine_data(lat, lon, days)
    weather = await get_weather_data(lat, lon, days)
    alerts = await get_incois_alerts(lat, lon)
    return {"marine": marine, "weather": weather, "alerts": alerts}


@router.get("/pois")
async def get_pois(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    amenity: str = Query("restaurant", max_length=40),
    radius_km: float = Query(5.0, ge=0.2, le=30),
):
    amenities = await query_amenities(lat, lon, amenity, radius_m=int(radius_km * 1000))
    attractions = await query_tourist_attractions(lat, lon, radius_m=int(radius_km * 1000))
    return {"amenities": amenities, "attractions": attractions}
