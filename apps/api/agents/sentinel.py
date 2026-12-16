"""Warden watch. One pass is pure enough to test. The loop is the production worker.

Alerts go only to the session that registered the beach. A signature is stored
with the watch and in alert history, so a restart does not send the same alert
again and a second worker loses the lease.
"""
import asyncio
import logging
import socket
from datetime import datetime, timezone

from agents.memory import list_watches, update_watch
from persistence.store import get_store
from realtime import deliver
from services.open_meteo import get_marine_data, get_weather_data
from services.suitability import classify_anomaly
from services.windows import build_live_report

logger = logging.getLogger(__name__)
SENTINEL_RUNNING = False


def _decision(report: dict) -> tuple[str, float] | None:
    score = report.get("score") or {}
    if score.get("score") is None:
        return None
    recommendation = report.get("recommendation") or {}
    category = recommendation.get("category") or score.get("category") or "CAUTION"
    return category, float(score["score"])


def _baseline_old(baseline: dict | None) -> bool:
    if not baseline or not baseline.get("fetched_at"):
        return True
    try:
        stamp = datetime.fromisoformat(baseline["fetched_at"])
    except ValueError:
        return True
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - stamp).total_seconds() > 6 * 3600


async def watch_once(fetch_marine=None, fetch_weather=None) -> list[dict]:
    """Score every active watch once. Returns the events that should be delivered."""
    fetch_marine = fetch_marine or get_marine_data
    fetch_weather = fetch_weather or get_weather_data
    events = []
    watches = (await list_watches())[:24]
    for watch in watches:
        if watch.get("lat") is None or watch.get("lon") is None:
            continue
        session_id = watch.get("session_id")
        beach_id = watch.get("beach_id")
        if not session_id or not beach_id:
            continue
        beach = {
            "id": beach_id,
            "name": watch.get("name"),
            "state": watch.get("state") or "",
            "lat": watch.get("lat"),
            "lon": watch.get("lon"),
        }
        persona = watch.get("persona") or "swim"
        marine, weather = await asyncio.gather(
            fetch_marine(beach["lat"], beach["lon"], days=2),
            fetch_weather(beach["lat"], beach["lon"], days=2),
        )
        report = build_live_report(beach, marine, weather, persona)
        stamp = datetime.now(timezone.utc).isoformat()
        if not report.get("available"):
            events.append({
                "type": "conditions",
                "beach_id": beach_id,
                "beach_name": beach["name"],
                "severity": "UNKNOWN",
                "score": None,
                "message": f"{beach['name']}: forecast unavailable. No safety score.",
                "session_id": session_id,
                "source": "unavailable",
                "fetched_at": report.get("fetched_at"),
                "timestamp": stamp,
                "agent": "Warden",
            })
            continue

        decision = _decision(report)
        if decision is None:
            continue
        category, score = decision
        now = report["now"]
        wave = now.get("wave_height_m")
        signature = f"{category}:{round(score)}:{None if wave is None else round(wave, 1)}"
        dangerous = category in ("DANGER", "CRITICAL") or score < 45

        baseline = await get_store().get_baseline(beach_id)
        if (
            baseline
            and baseline.get("wave_m") is not None
            and float(baseline["wave_m"]) > 0.05
            and wave is not None
            and not _baseline_old(baseline)
            and classify_anomaly(float(wave), float(baseline["wave_m"]))
        ):
            dangerous = True
            signature = f"surge:{round(float(wave), 1)}"
        if _baseline_old(baseline):
            await get_store().save_baseline(beach_id, wave, {"source": report.get("source")})

        events.append({
            "type": "conditions",
            "beach_id": beach_id,
            "beach_name": beach["name"],
            "severity": category,
            "score": score,
            "wave_height": wave,
            "message": (
                f"{beach['name']} {category} {score}/100 · {now.get('reason')} "
                f"· {report.get('source')} {report.get('fetched_at') or ''}"
            ).strip(),
            "session_id": session_id,
            "source": report.get("source"),
            "fetched_at": report.get("fetched_at"),
            "stale": report.get("stale"),
            "timestamp": stamp,
            "agent": "Warden",
        })

        if dangerous and watch.get("last_sig") != signature:
            message = (
                f"Warden alert at {beach['name']}: {category} {score}/100. {now.get('reason')}. "
                "This is a forecast threshold, not an official swim bulletin."
            )
            inserted = await get_store().record_alert(
                session_id, beach_id, signature, category, message, score,
            )
            if inserted:
                events.append({
                    "type": "marine_alert",
                    "beach_id": beach_id,
                    "beach_name": beach["name"],
                    "severity": category,
                    "score": score,
                    "wave_height": wave,
                    "message": message,
                    "session_id": session_id,
                    "source": report.get("source"),
                    "fetched_at": report.get("fetched_at"),
                    "timestamp": stamp,
                    "agent": "Warden",
                })
                itinerary_id = watch.get("itinerary_id")
                if itinerary_id:
                    from routers.itinerary import mutate_itinerary_for_hazard
                    result = await mutate_itinerary_for_hazard(itinerary_id, {
                        "max_severity": "CRITICAL" if category == "CRITICAL" else "HIGH",
                        "message": message,
                        "signature": signature,
                    })
                    if result.get("mutated_count"):
                        events.append({
                            "type": "itinerary_mutated",
                            "beach_name": beach["name"],
                            "severity": category,
                            "itinerary_id": itinerary_id,
                            "message": (
                                f"Navigator moved {result['mutated_count']} weather-dependent item"
                                f"{'s' if result['mutated_count'] != 1 else ''} on the {beach['name']} plan. {message}"
                            ),
                            "session_id": session_id,
                            "timestamp": stamp,
                            "agent": "Navigator",
                        })
            await update_watch(session_id, beach_id, last_sig=signature, last_score=score)
        elif not dangerous and watch.get("last_sig"):
            await update_watch(session_id, beach_id, last_sig=None, last_score=score)
    return events


async def sentinel_loop(interval_seconds: int = 45, publish: bool = False):
    global SENTINEL_RUNNING
    SENTINEL_RUNNING = True
    holder = socket.gethostname()
    logger.info("Warden watch started (publish=%s)", publish)
    await asyncio.sleep(5)

    while SENTINEL_RUNNING:
        try:
            leased = await get_store().try_lease(holder, interval_seconds + 20)
            if leased:
                events = await watch_once()
                for event in events:
                    if publish:
                        await get_store().publish_event(event)
                    else:
                        await deliver(event)
            else:
                logger.info("Warden lease held by another worker")
        except Exception as exc:
            logger.error("Warden watch error: %s", exc)
        await asyncio.sleep(interval_seconds)


def stop_sentinel():
    global SENTINEL_RUNNING
    SENTINEL_RUNNING = False
