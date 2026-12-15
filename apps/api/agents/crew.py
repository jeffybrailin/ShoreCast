"""Shorecast coastal crew.

Dispatcher reads the question. Hydrographer, Naturalist, and Concierge work
in parallel. Warden scores the hours. Navigator is the only agent that writes
the reply. Safety numbers come from tools, not from the model.
"""
import asyncio
import logging
import re
from dataclasses import dataclass, field

import httpx

from agents.memory import add_watch, last_focus, recent, remember
from config import get_settings
from data.beaches_india import BEACHES, beaches_by_state, find_beach, get_all_states
from db.emergency_seed import find_nearest_stations
from services.hazards import alerts_near, get_gdacs_alerts
from services.open_meteo import get_marine_data, get_weather_data
from services.overpass import query_amenities, query_tourist_attractions
from services.windows import build_live_report

logger = logging.getLogger(__name__)

INTERESTS = {
    "surfing": ("surf",),
    "snorkeling": ("snorkel", "scuba", "dive", "diving"),
    "heritage": ("heritage", "fort", "history", "temple"),
    "family": ("family", "kids", "children"),
    "pilgrimage": ("pilgrim", "sacred"),
    "eco": ("turtle", "eco", "dolphin"),
    "party": ("party", "nightlife"),
}

STATE_ALIASES = {
    "tn": "Tamil Nadu",
    "tamilnadu": "Tamil Nadu",
    "ap": "Andhra Pradesh",
    "andhra": "Andhra Pradesh",
    "andaman": "Andaman and Nicobar",
    "pondicherry": "Puducherry",
    "pondy": "Puducherry",
    "lakshadweep": "Lakshadweep",
}


@dataclass
class Intent:
    kind: str = "explore"
    persona: str = "swim"
    days: int = 3
    interests: list = field(default_factory=list)
    amenity: str | None = None
    beaches: list = field(default_factory=list)
    state: str | None = None
    follow_up: bool = False


def _persona(text: str) -> str:
    if any(word in text for word in ("kid", "child", "toddler", "family")):
        return "kids"
    if "surf" in text:
        return "surf"
    if any(word in text for word in ("snork", "scuba", "dive")):
        return "snorkel"
    return "swim"


def _interests(text: str) -> list[str]:
    found = []
    for name, words in INTERESTS.items():
        if any(word in text for word in words):
            found.append(name)
    return found


def _state_in(text: str) -> str | None:
    for alias, state in STATE_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", text):
            return state
    for state in sorted(get_all_states(), key=len, reverse=True):
        if state.lower() in text:
            return state
    return None


def _beaches_in(text: str) -> list[dict]:
    hits = []
    seen = set()
    for beach in sorted(BEACHES, key=lambda item: len(item["name"]), reverse=True):
        name = beach["name"].lower()
        short = name.replace(" beach", "").strip()
        if name in text or (len(short) >= 5 and re.search(rf"\b{re.escape(short)}\b", text)):
            if beach["id"] not in seen:
                hits.append(beach)
                seen.add(beach["id"])
    return hits[:3]


def parse_intent(message: str, session_id: str) -> Intent:
    text = message.lower()
    days = 3
    day_match = re.search(r"(\d+)\s*[- ]?\s*day", text)
    if day_match:
        days = max(1, min(7, int(day_match.group(1))))
    kind = "explore"
    if any(word in text for word in ("sos", "emergency", "police", "coast guard", "lifeguard", "drowning")):
        kind = "emergency"
    elif any(word in text for word in ("plan", "itinerary", "trip", "holiday")):
        kind = "itinerary"
    elif any(word in text for word in ("hotel", "stay", "resort", "restaurant", "food", "cafe", "eat")):
        kind = "amenities"
    elif any(word in text for word in ("attraction", "things to do", "visit", "spots", "see near")):
        kind = "attractions"
    elif any(word in text for word in ("safe", "swim", "wave", "tide", "weather", "condition", "wind", "uv")):
        kind = "safety"

    amenity = None
    if any(word in text for word in ("hotel", "stay", "resort")):
        amenity = "hotel"
    elif any(word in text for word in ("restaurant", "food", "eat", "cafe")):
        amenity = "restaurant"

    beaches = _beaches_in(text)
    state = _state_in(text)
    follow = False
    if not beaches and not state and any(word in text for word in ("there", "that beach", "same beach", "this beach", "it ")):
        focus = last_focus(session_id)
        if focus and focus.get("id"):
            beach = find_beach(focus.get("name", "")) or next((b for b in BEACHES if b["id"] == focus["id"]), None)
            if beach:
                beaches = [beach]
                follow = True
    if not beaches and state and kind in ("itinerary", "explore", "safety"):
        pool = beaches_by_state(state)
        interests = _interests(text)
        ranked = []
        for beach in pool:
            tags = beach.get("tags") or []
            if any(tag in tags or any(word in tag for word in INTERESTS.get(interest, ())) for interest in interests):
                ranked.append(beach)
        beaches = (ranked or pool)[:3]
    return Intent(
        kind=kind,
        persona=_persona(text),
        days=days,
        interests=_interests(text),
        amenity=amenity,
        beaches=beaches,
        state=state,
        follow_up=follow,
    )


def _naturalist(beach: dict) -> dict:
    tags = beach.get("tags") or []
    notes = []
    joined = " ".join(tags)
    if "turtle" in joined:
        notes.append("Turtle nesting can close part of the sand. Go with a local guide.")
    if "blue_flag" in tags:
        notes.append("Blue Flag beach: facilities and water checks are stricter than a typical shore.")
    if "cliff" in joined:
        notes.append("Cliff edges get slick in spray. Stay back when the wind is up.")
    if any(tag in tags for tag in ("snorkeling", "scuba", "coral", "reef")):
        notes.append("Snorkelling wants a short swell. Stay out when the wave period is long and the height is over a metre.")
    if "surfing" in tags:
        notes.append("Surf quality is period plus wind direction, not wave height alone.")
    month = datetime_month()
    season = beach.get("best_season") or ""
    in_season = _in_season(season, month)
    if in_season is False:
        notes.append(f"Outside the published best season ({season}).")
    elif in_season is True:
        notes.append(f"Inside the published best season ({season}).")
    return {
        "name": beach["name"],
        "state": beach["state"],
        "region": beach.get("region"),
        "tags": tags[:8],
        "best_season": season,
        "in_season": in_season,
        "notes": notes[:3],
        "description": beach.get("description", "")[:280],
    }


def datetime_month() -> int:
    from datetime import datetime
    return datetime.now().month


def _in_season(label: str, month: int):
    months = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    }
    parts = re.findall(r"[A-Za-z]{3}", label or "")
    if len(parts) < 2:
        return None
    start = months.get(parts[0].lower())
    end = months.get(parts[1].lower())
    if not start or not end:
        return None
    if start <= end:
        return start <= month <= end
    return month >= start or month <= end


async def _hydro(beach: dict, persona: str) -> dict:
    marine, weather = await asyncio.gather(
        get_marine_data(beach["lat"], beach["lon"], days=3),
        get_weather_data(beach["lat"], beach["lon"], days=3),
    )
    report = build_live_report(beach, marine, weather, persona)
    try:
        external = alerts_near(await get_gdacs_alerts(), beach["lat"], beach["lon"])
    except Exception:
        external = []
    if external:
        top = external[0]
        report.setdefault("hazards", []).append({
            "source": top["source"],
            "severity": top["severity"],
            "message": top["message"],
        })
        if top["severity"] in ("HIGH", "CRITICAL"):
            report["score"]["score"] = min(report["score"]["score"], 32)
            report["score"]["category"] = "DANGER" if top["severity"] == "HIGH" else "CRITICAL"
            report["score"]["color"] = "#dc2626" if top["severity"] == "HIGH" else "#7c3aed"
    else:
        report.setdefault("hazards", [])
    return report


async def _places(beach: dict, amenity: str) -> list[dict]:
    try:
        rows = await asyncio.wait_for(
            query_amenities(beach["lat"], beach["lon"], amenity, radius_m=6000),
            timeout=8,
        )
    except Exception as exc:
        logger.info("Overpass skipped: %s", exc)
        return []
    clean = []
    for row in rows or []:
        name = row.get("name")
        if not name or name == "Unknown":
            continue
        clean.append({"name": name, "kind": amenity})
        if len(clean) == 5:
            break
    return clean


async def _sights(beach: dict) -> list[dict]:
    try:
        rows = await asyncio.wait_for(
            query_tourist_attractions(beach["lat"], beach["lon"], radius_m=12000),
            timeout=8,
        )
    except Exception as exc:
        logger.info("Overpass sights skipped: %s", exc)
        return []
    clean = []
    for row in (rows or [])[:5]:
        name = row.get("name")
        if not name or name == "Unknown":
            continue
        clean.append({"name": name, "kind": row.get("tourism") or "attraction"})
    return clean


def _emergency(beach: dict) -> dict:
    def first(kind):
        rows = find_nearest_stations(beach["lat"], beach["lon"], station_type=kind, limit=1, radius_km=250)
        if not rows:
            return None
        row = rows[0]
        return {"name": row.get("name"), "distance_km": row.get("distance_km"), "phone": row.get("phone")}

    return {
        "police": first("police"),
        "marine_police": first("marine_police"),
        "coast_guard": first("coast_guard"),
        "lifeguard": first("lifeguard"),
        "emergency_number": "112",
        "coastguard_number": "1554",
    }


def _render(intent: Intent, reports: list[dict], notes: list[dict], places: dict, plan: dict | None) -> str:
    if not reports and intent.state:
        names = ", ".join(b["name"] for b in beaches_by_state(intent.state)[:8])
        return f"Beaches in {intent.state}: {names}. Name one and I will run the marine crew on it."
    if not reports:
        return (
            "Name an Indian beach or a coastal state. "
            "The crew can score swim hours, plan a few days, or find a hotel from OpenStreetMap."
        )
    lines = []
    for report, note in zip(reports, notes):
        score = report["score"]
        now = report["now"]
        shore = "onshore" if now.get("onshore") else "offshore or cross-shore" if now.get("onshore") is False else "wind direction unknown"
        lines.append(f"{report['name']} — {report.get('state')}")
        lines.append(f"Warden: {score['category']} {score['score']}/100 for {report['persona']}.")
        bits = []
        if now.get("wave_height_m") is not None:
            bits.append(f"wave {now['wave_height_m']}m")
        if now.get("wave_period_s") is not None:
            bits.append(f"period {now['wave_period_s']}s")
        if now.get("wind_speed_kmh") is not None:
            bits.append(f"wind {now['wind_speed_kmh']} km/h")
        if now.get("uv_index") is not None:
            bits.append(f"UV {now['uv_index']}")
        if now.get("temperature_c") is not None:
            bits.append(f"{now['temperature_c']}°C")
        lines.append("Now: " + ", ".join(bits) + f". Swell is {shore}.")
        if report.get("hazards"):
            lines.append("Hazard: " + report["hazards"][0]["message"])
        windows = report.get("windows") or []
        if windows:
            lines.append("Hours:")
            for window in windows[:4]:
                span = window["start"] if window["start"] == window["end"] else f"{window['start']}–{window['end']}"
                lines.append(f"- {span} {window['status']}: {window['reason']}")
        if report.get("sea_level_lows"):
            low = report["sea_level_lows"][0]
            lines.append(f"Next lower sea level on the model: {low['time']} ({low['height_m']} m). This is model sea level, not a port tide table.")
        if note.get("notes"):
            lines.append("Naturalist: " + " ".join(note["notes"]))
        elif note.get("description"):
            lines.append(note["description"])
        lines.append("")
    primary = reports[0]["name"]
    hotels = places.get("hotels") or []
    food = places.get("restaurants") or []
    sights = places.get("sights") or []
    if hotels:
        lines.append("Hotels nearby (OpenStreetMap):")
        for place in hotels:
            lines.append(f"- {place['name']}")
    if food:
        lines.append("Food nearby:")
        for place in food:
            lines.append(f"- {place['name']}")
    if sights:
        lines.append("Places nearby:")
        for place in sights:
            lines.append(f"- {place['name']}")
    emergency = places.get("emergency")
    if emergency and intent.kind == "emergency":
        lines.append(f"Emergency 112. Coast Guard {emergency['coastguard_number']}.")
        for key in ("lifeguard", "marine_police", "coast_guard", "police"):
            row = emergency.get(key)
            if row:
                lines.append(f"Nearest {key.replace('_', ' ')}: {row['name']} ({row['distance_km']} km).")
    elif emergency and emergency.get("police"):
        row = emergency["police"]
        lines.append(f"Nearest police: {row['name']} ({row['distance_km']} km). Emergency 112.")
    if plan:
        lines.append(f"Navigator saved a {plan['days_count']} day plan for {plan['destination']} (id {plan['id'][:8]}).")
        lines.append("Warden will watch this beach and move weather-dependent items if the score falls under 45.")
    elif intent.kind == "itinerary":
        lines.append(f"I can save this as a plan for {primary} if you say how many days.")
    lines.append("Numbers are from Open-Meteo for the hour shown. Ask me to watch a beach or change the plan.")
    return "\n".join(lines).strip()


async def _narrate(message: str, draft: str, history: list[dict]) -> str:
    settings = get_settings()
    if not settings.groq_api_key:
        return draft
    prior = "\n".join(f"{turn['role']}: {turn['content'][:400]}" for turn in history[-4:])
    payload = {
        "model": "llama-3.3-70b-versatile",
        "temperature": 0.2,
        "max_tokens": 700,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are Shorecast Navigator. Rewrite the crew brief for a phone. "
                    "Use only numbers and place names that appear in the brief. "
                    "Do not invent tides, hotels, or alerts. Keep the Warden category. "
                    "Answer in the user's language. Under 180 words."
                ),
            },
            {"role": "user", "content": f"Earlier:\n{prior}\n\nUser: {message}\n\nCrew brief:\n{draft}"},
        ],
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                json=payload,
            )
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"].strip()
            return text or draft
    except Exception as exc:
        logger.warning("Navigator LLM skipped: %s", exc)
        return draft


def _chunks(text: str, size: int = 60):
    buf = ""
    for word in text.split(" "):
        piece = word if not buf else " " + word
        if buf and len(buf) + len(piece) > size:
            yield buf + " "
            buf = word
        else:
            buf += piece
    if buf:
        yield buf


async def run_crew(message: str, session_id: str = "default"):
    history = recent(session_id)
    yield {"type": "agent", "agent": "Dispatcher", "status": "start", "summary": "Reading the question"}
    intent = parse_intent(message, session_id)
    focus = ", ".join(b["name"] for b in intent.beaches) or intent.state or "no beach yet"
    yield {
        "type": "agent",
        "agent": "Dispatcher",
        "status": "done",
        "summary": f"{intent.kind} · {intent.persona} · {focus}",
    }

    if not intent.beaches:
        notes, reports, places = [], [], {}
        yield {"type": "agent", "agent": "Hydrographer", "status": "done", "summary": "No coordinates to score"}
        yield {"type": "agent", "agent": "Naturalist", "status": "done", "summary": "Waiting for a beach"}
        yield {"type": "agent", "agent": "Concierge", "status": "done", "summary": "Waiting for a beach"}
        yield {"type": "agent", "agent": "Warden", "status": "done", "summary": "Nothing to clear"}
    else:
        yield {"type": "agent", "agent": "Hydrographer", "status": "start", "summary": "Fetching Open-Meteo hours"}
        yield {"type": "agent", "agent": "Naturalist", "status": "start", "summary": "Reading beach character"}
        yield {"type": "agent", "agent": "Concierge", "status": "start", "summary": "Checking maps and help"}

        async def concierge_one(beach):
            hotels, food, sights = [], [], []
            if intent.kind in ("amenities", "itinerary", "explore") or intent.amenity:
                amenity = intent.amenity or "hotel"
                if amenity == "hotel":
                    hotels = await _places(beach, "hotel")
                else:
                    food = await _places(beach, "restaurant")
                if intent.kind in ("itinerary", "attractions", "explore"):
                    sights = await _sights(beach)
            emergency = _emergency(beach) if intent.kind == "emergency" or intent.kind == "safety" else None
            return hotels, food, sights, emergency

        hydro_task = asyncio.gather(*[_hydro(b, intent.persona) for b in intent.beaches], return_exceptions=True)
        nature = [_naturalist(b) for b in intent.beaches]
        place_task = asyncio.gather(*[concierge_one(b) for b in intent.beaches], return_exceptions=True)
        raw_reports, raw_places = await asyncio.gather(hydro_task, place_task)

        reports = []
        notes = []
        for beach, result, note in zip(intent.beaches, raw_reports, nature):
            if isinstance(result, Exception):
                logger.warning("Hydrographer failed for %s: %s", beach["name"], result)
                continue
            reports.append(result)
            notes.append(note)

        places = {"hotels": [], "restaurants": [], "sights": [], "emergency": None}
        for result in raw_places:
            if isinstance(result, Exception):
                continue
            hotels, food, sights, emergency = result
            places["hotels"].extend(hotels)
            places["restaurants"].extend(food)
            places["sights"].extend(sights)
            if emergency and not places["emergency"]:
                places["emergency"] = emergency

        yield {
            "type": "agent",
            "agent": "Hydrographer",
            "status": "done",
            "summary": f"{len(reports)} forecast{'s' if len(reports) != 1 else ''} · {reports[0]['source']}" if reports else "forecast failed",
        }
        yield {
            "type": "agent",
            "agent": "Naturalist",
            "status": "done",
            "summary": (notes[0]["notes"][0] if notes and notes[0]["notes"] else "Season and tags checked") if notes else "No beach notes",
        }
        place_bits = []
        if places["hotels"]:
            place_bits.append(f"{len(places['hotels'])} stays")
        if places["restaurants"]:
            place_bits.append(f"{len(places['restaurants'])} food stops")
        if places["sights"]:
            place_bits.append(f"{len(places['sights'])} sights")
        if places["emergency"]:
            place_bits.append("emergency desk")
        if not place_bits and intent.kind in ("amenities", "itinerary", "attractions", "explore", "emergency"):
            place_bits.append("OpenStreetMap had no named places in range")
        yield {
            "type": "agent",
            "agent": "Concierge",
            "status": "done",
            "summary": ", ".join(place_bits) if place_bits else "No map call needed",
        }

        primary = reports[0] if reports else None
        if primary:
            score = primary["score"]
            yield {
                "type": "agent",
                "agent": "Warden",
                "status": "done",
                "summary": f"{primary['name']} {score['category']} {score['score']}/100",
            }
            source = next((b for b in intent.beaches if b["id"] == primary["beach_id"]), intent.beaches[0])
            add_watch({
                "beach_id": source["id"],
                "name": source["name"],
                "state": source.get("state"),
                "lat": source["lat"],
                "lon": source["lon"],
                "session_id": session_id,
                "persona": intent.persona,
                "itinerary_id": None,
            })
        else:
            yield {"type": "agent", "agent": "Warden", "status": "done", "summary": "No score"}

    plan = None
    if intent.kind == "itinerary" and intent.beaches:
        from routers.itinerary import create_itinerary_record
        destination = intent.beaches[0]["name"]
        plan = create_itinerary_record(
            user_id=session_id,
            title=f"{intent.days} days at {destination}",
            destination=destination,
            days=intent.days,
            interests=intent.interests or ["family"],
        )
        add_watch({
            "beach_id": intent.beaches[0]["id"],
            "name": intent.beaches[0]["name"],
            "state": intent.beaches[0]["state"],
            "lat": intent.beaches[0]["lat"],
            "lon": intent.beaches[0]["lon"],
            "session_id": session_id,
            "persona": intent.persona,
            "itinerary_id": plan["id"],
        })
        plan = {**plan, "days_count": intent.days}

    yield {"type": "agent", "agent": "Navigator", "status": "start", "summary": "Writing the brief"}
    draft = _render(intent, reports if intent.beaches else [], notes if intent.beaches else [], places if intent.beaches else {}, plan)
    text = await _narrate(message, draft, history)
    focus_meta = None
    if intent.beaches:
        beach = intent.beaches[0]
        focus_meta = {"id": beach["id"], "name": beach["name"], "state": beach["state"]}
    remember(session_id, "user", message, {"focus": focus_meta} if focus_meta else None)
    remember(session_id, "assistant", text, {"focus": focus_meta} if focus_meta else None)
    yield {"type": "agent", "agent": "Navigator", "status": "done", "summary": "Brief ready"}
    for chunk in _chunks(text):
        yield {"type": "token", "content": chunk}
        await asyncio.sleep(0.012)
    if plan:
        yield {
            "type": "itinerary",
            "id": plan["id"],
            "title": plan["title"],
            "destination": plan["destination"],
        }
    yield {"type": "done"}


async def answer(message: str, session_id: str = "default") -> str:
    parts = []
    async for event in run_crew(message, session_id):
        if event.get("type") == "token":
            parts.append(event.get("content") or "")
    return "".join(parts)
