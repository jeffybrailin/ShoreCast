"""Warden watch. One pass is pure enough to test. The loop is the production worker.

Alerts go only to the session that registered the beach. A signature is stored
with the watch and in alert history, so a restart does not send the same alert
again and a second worker loses the lease.
"""
import asyncio
import logging
import random
import socket
from datetime import datetime, timezone

from agents.memory import list_watches, update_watch
from cache.sentinel_heartbeat import record_external_pass
from persistence.store import get_store
from realtime import deliver
from services.open_meteo import get_marine_data, get_weather_data
from services.suitability import classify_anomaly
from services.windows import build_live_report

logger = logging.getLogger(__name__)
SENTINEL_RUNNING = False
LAST_SUCCESS = None
LAST_ERROR = None


def next_delay(failures: int, interval_seconds: int) -> float:
    """Provider cadence when healthy, exponential backoff after a failed pass."""
    if failures <= 0:
        return float(interval_seconds)
    return float(min(3600, interval_seconds * (2 ** min(failures, 5))))


def worker_status() -> dict:
    return {
        "running": SENTINEL_RUNNING,
        "last_success": LAST_SUCCESS,
        "last_error": LAST_ERROR,
    }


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
                    saved = await get_store().get_itinerary(itinerary_id)
                    hazard = {
                        "max_severity": "CRITICAL" if category == "CRITICAL" else "HIGH",
                        "message": message,
                        "signature": signature,
                    }
                    if saved and saved.get("auto_apply"):
                        from routers.itinerary import mutate_itinerary_for_hazard
                        result = await mutate_itinerary_for_hazard(itinerary_id, hazard)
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
                    else:
                        from routers.itinerary import propose_itinerary_revision
                        result = await propose_itinerary_revision(itinerary_id, hazard)
                        if result.get("proposed"):
                            events.append({
                                "type": "itinerary_proposal",
                                "beach_name": beach["name"],
                                "severity": category,
                                "itinerary_id": itinerary_id,
                                "message": (
                                    f"Navigator proposed a change for {beach['name']}. "
                                    f"The saved plan is unchanged until you accept it. {message}"
                                ),
                                "session_id": session_id,
                                "timestamp": stamp,
                                "agent": "Navigator",
                            })
            await update_watch(session_id, beach_id, last_sig=signature, last_score=score)
        elif not dangerous and watch.get("last_sig"):
            await update_watch(session_id, beach_id, last_sig=None, last_score=score)
    return events


async def sentinel_loop(interval_seconds: int = 600, publish: bool = False):
    global SENTINEL_RUNNING, LAST_SUCCESS, LAST_ERROR
    SENTINEL_RUNNING = True
    holder = socket.gethostname()
    failures = 0
    logger.info("Warden watch started (publish=%s, interval=%ss)", publish, interval_seconds)
    await asyncio.sleep(5)

    while SENTINEL_RUNNING:
        leased = False
        try:
            leased = await get_store().try_lease(holder, interval_seconds + 20)
            if leased:
                events = await watch_once()
                for event in events:
                    if publish:
                        await get_store().publish_event(event)
                    else:
                        await deliver(event)
                LAST_SUCCESS = datetime.now(timezone.utc).isoformat()
                LAST_ERROR = None
                failures = 0
                if publish:
                    await record_external_pass(last_success=LAST_SUCCESS, failed=False, interval=interval_seconds)
            else:
                logger.info("Warden lease held by another worker")
        except Exception as exc:
            failures += 1
            LAST_ERROR = str(exc)
            logger.error("Warden watch error: %s", exc)
            if publish and leased:
                await record_external_pass(last_success=LAST_SUCCESS, failed=True, interval=interval_seconds)
        delay = next_delay(failures, interval_seconds) * random.uniform(0.85, 1.15)
        await asyncio.sleep(delay)


def stop_sentinel():
    global SENTINEL_RUNNING
    SENTINEL_RUNNING = False
