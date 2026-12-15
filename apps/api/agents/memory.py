"""Session turns and beach watches. File-backed so the crew works without Postgres."""
import json
import os
from datetime import datetime, timezone
from threading import Lock

_LOCK = Lock()
_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
_SESSIONS = os.path.join(_DIR, "session_memory.json")
_WATCHES = os.path.join(_DIR, "watches.json")


def _read(path: str):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError):
        return {}


def _write(path: str, payload):
    os.makedirs(_DIR, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(payload, handle)
    os.replace(tmp, path)


def remember(session_id: str, role: str, content: str, meta: dict | None = None):
    with _LOCK:
        data = _read(_SESSIONS)
        turns = data.get(session_id, [])
        turns.append({
            "role": role,
            "content": content[:4000],
            "meta": meta or {},
            "at": datetime.now(timezone.utc).isoformat(),
        })
        data[session_id] = turns[-24:]
        _write(_SESSIONS, data)


def recent(session_id: str, limit: int = 8) -> list[dict]:
    data = _read(_SESSIONS)
    return data.get(session_id, [])[-limit:]


def last_focus(session_id: str) -> dict | None:
    for turn in reversed(recent(session_id, 12)):
        focus = (turn.get("meta") or {}).get("focus")
        if focus:
            return focus
    return None


def add_watch(watch: dict):
    with _LOCK:
        data = _read(_WATCHES)
        items = data.get("watches", [])
        items = [item for item in items if item.get("beach_id") != watch.get("beach_id")]
        watch = {**watch, "updated_at": datetime.now(timezone.utc).isoformat()}
        items.insert(0, watch)
        data["watches"] = items[:12]
        _write(_WATCHES, data)


def list_watches() -> list[dict]:
    return _read(_WATCHES).get("watches", [])


def update_watch(beach_id: str, **fields):
    with _LOCK:
        data = _read(_WATCHES)
        for item in data.get("watches", []):
            if item.get("beach_id") == beach_id:
                item.update(fields)
        _write(_WATCHES, data)
