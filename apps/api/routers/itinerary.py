"""Itinerary management with agent mutation support."""
import copy
import uuid
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from persistence.store import get_store
from routers.deps import require_session

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/itinerary", tags=["itinerary"])


class ItineraryCreate(BaseModel):
    user_id: str = ""
    title: str = Field(min_length=1, max_length=120)
    destination: str = Field(min_length=1, max_length=120)
    days: int = Field(default=3, ge=1, le=7)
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
    affected_item_ids: list[str] = []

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

async def create_itinerary_record(user_id: str, title: str, destination: str, days: int = 3, interests: list | None = None) -> dict:
    iid = str(uuid.uuid4())
    day_plan = _build_days(days, interests or [], destination)
    it = {
        "id": iid,
        "user_id": user_id,
        "session_id": user_id,
        "title": title,
        "destination": destination,
        "status": "active",
        "days": day_plan,
        "days_count": days,
        "mutations": [],
        "last_hazard_sig": None,
        "pending_proposal": None,
        "versions": [],
        "auto_apply": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    return await get_store().save_itinerary(it)


async def propose_itinerary_revision(itinerary_id: str, hazard: dict) -> dict:
    """Store a revision. Leave the accepted days in place until the user accepts."""
    result = {"proposed": False}

    def apply(it):
        if not it:
            result["error"] = "missing"
            return None
        signature = hazard.get("signature")
        pending = it.get("pending_proposal") or {}
        if signature and (it.get("last_hazard_sig") == signature or pending.get("signature") == signature):
            result["duplicate"] = True
            return it
        affected = [
            item["id"]
            for day in it.get("days") or []
            for item in day.get("items") or []
            if item.get("weather_dependency") and item.get("status") == "scheduled"
        ]
        if not affected:
            return it
        it.setdefault("versions", [])
        if not any(version.get("reason") == "original" for version in it["versions"]):
            it["versions"].append({
                "saved_at": datetime.now(timezone.utc).isoformat(),
                "reason": "original",
                "days": copy.deepcopy(it.get("days") or []),
            })
        message = hazard.get("message") or "Forecast threshold crossed"
        it["pending_proposal"] = {
            "signature": signature,
            "message": message,
            "severity": hazard.get("max_severity") or "HIGH",
            "affected_item_ids": affected,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        if signature:
            it["last_hazard_sig"] = signature
        it["status"] = "proposal_pending"
        result["proposed"] = True
        result["affected_item_ids"] = affected
        return it

    await get_store().update_itinerary(itinerary_id, apply)
    return result


async def accept_itinerary_proposal(itinerary_id: str) -> dict:
    current = await get_store().get_itinerary(itinerary_id)
    proposal = (current or {}).get("pending_proposal")
    if not proposal:
        return {"applied": False, "error": "no proposal"}

    def stage(it):
        if not it or not it.get("pending_proposal"):
            return it
        it.setdefault("versions", []).append({
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "reason": "before proposal accept",
            "days": copy.deepcopy(it.get("days") or []),
        })
        it["pending_proposal"] = None
        it["last_hazard_sig"] = None
        return it

    await get_store().update_itinerary(itinerary_id, stage)
    result = await mutate_itinerary_for_hazard(itinerary_id, {
        "signature": proposal.get("signature"),
        "message": proposal.get("message"),
        "max_severity": "CRITICAL" if proposal.get("severity") == "CRITICAL" else "HIGH",
    }, proposal.get("affected_item_ids"))
    result["applied"] = bool(result.get("mutated_count"))
    return result


async def reject_itinerary_proposal(itinerary_id: str) -> dict:
    result = {"rejected": False}

    def apply(it):
        if not it or not it.get("pending_proposal"):
            return it
        it["pending_proposal"] = None
        if it.get("status") == "proposal_pending":
            it["status"] = "active"
        result["rejected"] = True
        return it

    await get_store().update_itinerary(itinerary_id, apply)
    return result


async def mutate_itinerary_for_hazard(itinerary_id: str, hazard: dict, affected_item_ids: list | None = None) -> dict:
    result = {"mutated_count": 0}

    def apply(it):
        if not it:
            result["error"] = "missing"
            return None
        signature = hazard.get("signature")
        if signature and it.get("last_hazard_sig") == signature:
            result["duplicate"] = True
            result["itinerary_status"] = it["status"]
            return it
        chosen = affected_item_ids
        if not chosen:
            chosen = [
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
                if item["id"] not in chosen:
                    continue
                if item.get("status") in ("cancelled", "rescheduled") and signature:
                    continue
                if sev == "CRITICAL":
                    item["status"] = "cancelled"
                    action = "cancelled"
                else:
                    try:
                        shifted = datetime.strptime(item["time"], "%H:%M") + timedelta(hours=4)
                        item["time"] = shifted.strftime("%H:%M")
                    except Exception:
                        pass
                    item["status"] = "rescheduled"
                    action = "rescheduled"
                item["agent_notes"] = f"Auto-{action} by Navigator. Reason: {msg} (Severity: {sev})"
                mutations.append({
                    "item_id": item["id"], "action": action, "reason": msg,
                    "agent": "navigator", "timestamp": datetime.now(timezone.utc).isoformat(),
                })
        it.setdefault("mutations", []).extend(mutations)
        if signature:
            it["last_hazard_sig"] = signature
        if any(item["action"] == "cancelled" for item in mutations):
            it["status"] = "emergency_pivoted"
        elif mutations:
            it["status"] = "rescheduled"
        result["mutated_count"] = len(mutations)
        result["mutations"] = mutations
        result["itinerary_status"] = it["status"]
        return it

    await get_store().update_itinerary(itinerary_id, apply)
    return result


def _owns(itinerary: dict, session_id: str) -> bool:
    return session_id in (itinerary.get("user_id"), itinerary.get("session_id"))


@router.get("/user/{user_id}")
async def list_itineraries(user_id: str, session_id: str = Depends(require_session)):
    if user_id != session_id:
        raise HTTPException(403, "That session is not yours")
    return {"itineraries": await get_store().list_itineraries(session_id)}


@router.post("")
async def create_itinerary(req: ItineraryCreate, session_id: str = Depends(require_session)):
    return await create_itinerary_record(session_id, req.title, req.destination, req.days, req.interests)


@router.get("/{itinerary_id}")
async def get_itinerary(itinerary_id: str, session_id: str = Depends(require_session)):
    it = await get_store().get_itinerary(itinerary_id)
    if not it:
        raise HTTPException(404, "Itinerary not found")
    if not _owns(it, session_id):
        raise HTTPException(403, "That itinerary belongs to another session")
    return it


@router.post("/{itinerary_id}/agent-mutate")
async def agent_mutate(itinerary_id: str, req: MutateRequest, session_id: str = Depends(require_session)):
    it = await get_store().get_itinerary(itinerary_id)
    if not it:
        raise HTTPException(404, "Itinerary not found")
    if not _owns(it, session_id):
        raise HTTPException(403, "That itinerary belongs to another session")
    result = await mutate_itinerary_for_hazard(itinerary_id, req.hazard, req.affected_item_ids or None)
    if result.get("error"):
        raise HTTPException(404, "Itinerary not found")
    return result


@router.post("/{itinerary_id}/proposal/accept")
async def accept_proposal(itinerary_id: str, session_id: str = Depends(require_session)):
    it = await get_store().get_itinerary(itinerary_id)
    if not it:
        raise HTTPException(404, "Itinerary not found")
    if not _owns(it, session_id):
        raise HTTPException(403, "That itinerary belongs to another session")
    return await accept_itinerary_proposal(itinerary_id)


@router.post("/{itinerary_id}/proposal/reject")
async def reject_proposal(itinerary_id: str, session_id: str = Depends(require_session)):
    it = await get_store().get_itinerary(itinerary_id)
    if not it:
        raise HTTPException(404, "Itinerary not found")
    if not _owns(it, session_id):
        raise HTTPException(403, "That itinerary belongs to another session")
    return await reject_itinerary_proposal(itinerary_id)


@router.get("/{itinerary_id}/mutations")
async def get_mutations(itinerary_id: str, session_id: str = Depends(require_session)):
    it = await get_store().get_itinerary(itinerary_id)
    if not it:
        raise HTTPException(404, "Itinerary not found")
    if not _owns(it, session_id):
        raise HTTPException(403, "That itinerary belongs to another session")
    return {"mutations": it.get("mutations", [])}
