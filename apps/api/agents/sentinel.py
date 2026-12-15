"""Warden watch loop. Only beaches the crew is tracking, then push to the websocket."""
import asyncio
import logging
from datetime import datetime, timezone

from agents.memory import list_watches, update_watch
from services.open_meteo import get_marine_data, get_weather_data
from services.windows import build_live_report

logger = logging.getLogger(__name__)
SENTINEL_RUNNING = False


async def _broadcast(message: dict):
    from routers.ws import broadcast_alert
    await broadcast_alert(message)


async def sentinel_loop(interval_seconds: int = 45):
    global SENTINEL_RUNNING
    SENTINEL_RUNNING = True
    logger.info("Warden watch started")
    await asyncio.sleep(5)

    while SENTINEL_RUNNING:
        try:
            watches = list_watches()[:8]
            for watch in watches:
                if not SENTINEL_RUNNING:
                    break
                beach = {
                    "id": watch.get("beach_id"),
                    "name": watch.get("name"),
                    "state": watch.get("state") or "",
                    "lat": watch.get("lat"),
                    "lon": watch.get("lon"),
                }
                if beach["lat"] is None or beach["lon"] is None:
                    continue
                persona = watch.get("persona") or "swim"
                marine, weather = await asyncio.gather(
                    get_marine_data(beach["lat"], beach["lon"], days=2),
                    get_weather_data(beach["lat"], beach["lon"], days=2),
                )
                report = build_live_report(beach, marine, weather, persona)
                score = report["score"]
                now = report["now"]
                stamp = datetime.now(timezone.utc).isoformat()
                await _broadcast({
                    "type": "conditions",
                    "beach_id": beach["id"],
                    "beach_name": beach["name"],
                    "severity": score["category"],
                    "score": score["score"],
                    "wave_height": now.get("wave_height_m"),
                    "message": f"{beach['name']} {score['category']} {score['score']}/100 · {now.get('reason')}",
                    "session_id": watch.get("session_id"),
                    "timestamp": stamp,
                    "agent": "Warden",
                })

                signature = f"{score['category']}:{now.get('time')}:{now.get('wave_height_m')}"
                dangerous = score["category"] in ("DANGER", "CRITICAL") or score["score"] < 45
                if dangerous and watch.get("last_sig") != signature:
                    message = (
                        f"Warden alert at {beach['name']}: {score['category']} {score['score']}/100. "
                        f"{now.get('reason')}"
                    )
                    await _broadcast({
                        "type": "marine_alert",
                        "beach_id": beach["id"],
                        "beach_name": beach["name"],
                        "severity": score["category"],
                        "score": score["score"],
                        "wave_height": now.get("wave_height_m"),
                        "message": message,
                        "session_id": watch.get("session_id"),
                        "timestamp": stamp,
                        "agent": "Warden",
                    })
                    itinerary_id = watch.get("itinerary_id")
                    if itinerary_id:
                        from routers.itinerary import mutate_itinerary_for_hazard
                        result = mutate_itinerary_for_hazard(itinerary_id, {
                            "max_severity": score["category"] if score["category"] in ("CRITICAL",) else "HIGH",
                            "message": message,
                        })
                        if result.get("mutated_count"):
                            await _broadcast({
                                "type": "itinerary_mutated",
                                "beach_name": beach["name"],
                                "severity": score["category"],
                                "itinerary_id": itinerary_id,
                                "message": (
                                    f"Navigator moved {result['mutated_count']} weather-dependent item"
                                    f"{'s' if result['mutated_count'] != 1 else ''} on the {beach['name']} plan. {message}"
                                ),
                                "session_id": watch.get("session_id"),
                                "timestamp": stamp,
                                "agent": "Navigator",
                            })
                    update_watch(beach["id"], last_sig=signature)
        except Exception as exc:
            logger.error("Warden watch error: %s", exc)

        await asyncio.sleep(interval_seconds)


def stop_sentinel():
    global SENTINEL_RUNNING
    SENTINEL_RUNNING = False
