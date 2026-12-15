"""Itinerary management with agent mutation support."""
import json, os, uuid, logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/itinerary", tags=["itinerary"])

DB_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "itineraries.json")
os.makedirs(os.path.dirname(DB_FILE), exist_ok=True)

def _load() -> dict:
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE) as f: return json.load(f)
        except Exception: pass
    return {}

def _save(data: dict):
    with open(DB_FILE, "w") as f: json.dump(data, f, indent=2)

class ItineraryCreate(BaseModel):
    user_id: str
    title: str
    destination: str
    days: int = 3
    interests: list[str] = []

class ActivityItem(BaseModel):
    time: str
    activity: str
    location: str
    beach_id: Optional[str] = None
    weather_dependency: bool = False
    tide_dependency: Optional[str] = None

class MutateRequest(BaseModel):
    hazard: dict
    affected_item_ids: list[str]

TEMPLATE_ACTIVITIES = {
    "surfing":     [{"time":"07:00","activity":"Early morning surf session","weather_dependency":True},{"time":"16:00","activity":"Sunset surf & bodyboard","weather_dependency":True}],
    "snorkeling":  [{"time":"09:00","activity":"Snorkeling expedition","weather_dependency":True,"tide_dependency":"low"},{"time":"14:00","activity":"Marine life identification","weather_dependency":True}],
    "heritage":    [{"time":"08:00","activity":"Temple/Fort heritage walk","weather_dependency":False},{"time":"11:00","activity":"Archaeological site visit","weather_dependency":False}],
    "family":      [{"time":"08:30","activity":"Beach morning walk & breakfast","weather_dependency":False},{"time":"10:30","activity":"Beach games & sandcastle building","weather_dependency":False},{"time":"16:00","activity":"Sunset at beach with snacks","weather_dependency":False}],
    "pilgrimage":  [{"time":"06:00","activity":"Morning puja at seafront temple","weather_dependency":False},{"time":"10:00","activity":"Sacred bathing ghat ritual","weather_dependency":False}],
    "eco":         [{"time":"06:30","activity":"Turtle nesting site tour (guide required)","weather_dependency":False},{"time":"09:00","activity":"Mangrove boat safari","weather_dependency":True},{"time":"16:00","activity":"Marine conservation volunteer activity","weather_dependency":False}],
}

def _build_days(days_count: int, interests: list[str], destination: str) -> list[dict]:
    from datetime import date, timedelta
    today = date.today()
    result = []
    for d in range(days_count):
        activities = []
        for interest in (interests or ["family"]):
            templates = TEMPLATE_ACTIVITIES.get(interest, TEMPLATE_ACTIVITIES["family"])
            for t in templates[:2]:
                activities.append({
                    "id": str(uuid.uuid4())[:8],
                    "time": t["time"],
                    "activity": t["activity"],
                    "location": destination,
                    "beach_id": None,
                    "status": "scheduled",
                    "weather_dependency": t.get("weather_dependency", False),
                    "tide_dependency": t.get("tide_dependency"),
                    "agent_notes": None,
                })
        # Standard meals
        activities += [
            {"id": str(uuid.uuid4())[:8],"time":"07:30","activity":"Breakfast at beachside cafe","location":destination,"status":"scheduled","weather_dependency":False,"tide_dependency":None,"agent_notes":None},
            {"id": str(uuid.uuid4())[:8],"time":"13:00","activity":"Fresh seafood lunch at local restaurant","location":destination,"status":"scheduled","weather_dependency":False,"tide_dependency":None,"agent_notes":None},
            {"id": str(uuid.uuid4())[:8],"time":"19:30","activity":"Sunset dinner & evening stroll","location":destination,"status":"scheduled","weather_dependency":False,"tide_dependency":None,"agent_notes":None},
        ]
        activities.sort(key=lambda x: x["time"])
        result.append({"date": str(today + timedelta(days=d)), "items": activities})
    return result

def create_itinerary_record(user_id: str, title: str, destination: str, days: int = 3, interests: list | None = None) -> dict:
    db = _load()
    iid = str(uuid.uuid4())
    day_plan = _build_days(days, interests or [], destination)
    it = {
        "id": iid, "user_id": user_id, "title": title,
        "destination": destination, "status": "active",
        "days": day_plan,
        "days_count": days,
        "mutations": [], "created_at": datetime.now(timezone.utc).isoformat(),
    }
    db[iid] = it
    _save(db)
    return it


def mutate_itinerary_for_hazard(itinerary_id: str, hazard: dict, affected_item_ids: list | None = None) -> dict:
    db = _load()
    it = db.get(itinerary_id)
    if not it:
        return {"mutated_count": 0, "error": "missing"}
    if affected_item_ids is None:
        affected_item_ids = [
            item["id"]
            for day in it["days"]
            for item in day["items"]
            if item.get("weather_dependency") and item.get("status") == "scheduled"
        ]
    mutations = []
    sev = hazard.get("max_severity", "MEDIUM")
    msg = "Marine hazard alert"
    if hazard.get("hazards"):
        msg = hazard["hazards"][0].get("message", msg)
    elif hazard.get("message"):
        msg = hazard["message"]
    for day in it["days"]:
        for item in day["items"]:
            if item["id"] not in affected_item_ids:
                continue
            if sev == "CRITICAL":
                item["status"] = "cancelled"
                action = "cancelled"
            else:
                try:
                    t = datetime.strptime(item["time"], "%H:%M") + timedelta(hours=4)
                    item["time"] = t.strftime("%H:%M")
                except Exception:
                    pass
                item["status"] = "rescheduled"
                action = "rescheduled"
            item["agent_notes"] = f"Auto-{action} by Warden. Reason: {msg} (Severity: {sev})"
            mutations.append({
                "item_id": item["id"], "action": action, "reason": msg,
                "agent": "warden", "timestamp": datetime.now(timezone.utc).isoformat(),
            })
    it["mutations"].extend(mutations)
    if any(m["action"] == "cancelled" for m in mutations):
        it["status"] = "emergency_pivoted"
    db[itinerary_id] = it
    _save(db)
    return {"mutated_count": len(mutations), "mutations": mutations, "itinerary_status": it["status"]}


@router.get("/user/{user_id}")
async def list_itineraries(user_id: str):
    db = _load()
    user_its = [v for v in db.values() if v.get("user_id") == user_id]
    user_its.sort(key=lambda x: x.get("created_at",""), reverse=True)
    return {"itineraries": user_its}

@router.post("")
async def create_itinerary(req: ItineraryCreate):
    return create_itinerary_record(req.user_id, req.title, req.destination, req.days, req.interests)

@router.get("/{itinerary_id}")
async def get_itinerary(itinerary_id: str):
    db = _load()
    it = db.get(itinerary_id)
    if not it: raise HTTPException(404, "Itinerary not found")
    return it

@router.post("/{itinerary_id}/agent-mutate")
async def agent_mutate(itinerary_id: str, req: MutateRequest):
    result = mutate_itinerary_for_hazard(itinerary_id, req.hazard, req.affected_item_ids)
    if result.get("error"):
        raise HTTPException(404, "Itinerary not found")
    return result

@router.get("/{itinerary_id}/mutations")
async def get_mutations(itinerary_id: str):
    db = _load()
    it = db.get(itinerary_id)
    if not it: raise HTTPException(404, "Itinerary not found")
    return {"mutations": it.get("mutations",[])}
