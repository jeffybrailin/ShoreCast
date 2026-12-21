"""Session, itinerary, watch, and alert storage.

Postgres is the production backend. A JSON directory is the development
fallback when Postgres is down. Both backends keep the same records, so a
restart does not drop a conversation, a plan, or the last alert signature.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from threading import Lock

logger = logging.getLogger(__name__)

_STORE = None


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime | None = None) -> str:
    return (value or _now()).isoformat()


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _tokens_match(stored: str, token: str) -> bool:
    if not stored or not token:
        return False
    return hmac.compare_digest(stored, _hash_token(token))


SESSION_IDLE = timedelta(days=14)
TICKET_TTL = timedelta(seconds=60)


def _parse_time(value) -> datetime | None:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _idle(last_active) -> bool:
    stamp = _parse_time(last_active)
    return bool(stamp and _now() - stamp > SESSION_IDLE)


def data_dir() -> str:
    from config import get_settings
    configured = get_settings().shorecast_data_dir
    if configured:
        return configured
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def _json_field(row, key):
    if key not in row.keys() or row[key] is None:
        return None
    value = row[key]
    if isinstance(value, str):
        return json.loads(value)
    return value


def _split_sql(sql: str) -> list[str]:
    statements = []
    buf: list[str] = []
    for line in sql.splitlines():
        if line.strip().startswith("--"):
            continue
        buf.append(line)
        if line.rstrip().endswith(";"):
            statement = "\n".join(buf).strip()
            if statement:
                statements.append(statement)
            buf = []
    tail = "\n".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


class FileStore:
    kind = "file"

    def __init__(self, directory: str):
        self.directory = directory
        self._lock = Lock()
        os.makedirs(directory, exist_ok=True)

    def _path(self, name: str) -> str:
        return os.path.join(self.directory, name)

    def _read(self, name: str):
        path = self._path(name)
        if not os.path.exists(path):
            return {}
        try:
            with open(path, encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, json.JSONDecodeError):
            logger.warning("Ignoring unreadable store file %s", name)
            return {}

    def _write(self, name: str, payload):
        path = self._path(name)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(payload, handle)
        os.replace(tmp, path)

    async def create_session(self) -> dict:
        session_id = str(uuid.uuid4())
        token = secrets.token_urlsafe(32)
        with self._lock:
            data = self._read("sessions.json")
            data[session_id] = {
                "token_hash": _hash_token(token),
                "created_at": _iso(),
                "last_active": _iso(),
            }
            self._write("sessions.json", data)
        return {"session_id": session_id, "token": token}

    async def session_ok(self, session_id: str, token: str) -> bool:
        data = self._read("sessions.json")
        row = data.get(session_id)
        if not row or row.get("revoked_at") or _idle(row.get("last_active")):
            return False
        if not _tokens_match(row.get("token_hash", ""), token):
            return False
        with self._lock:
            data = self._read("sessions.json")
            if session_id in data:
                data[session_id]["last_active"] = _iso()
                self._write("sessions.json", data)
        return True

    async def issue_ws_ticket(self, session_id: str, token: str) -> str | None:
        if not await self.session_ok(session_id, token):
            return None
        ticket = secrets.token_urlsafe(24)
        with self._lock:
            data = self._read("ws_tickets.json")
            data[_hash_token(ticket)] = {
                "session_id": session_id,
                "expires_at": (_now() + TICKET_TTL).isoformat(),
                "used": False,
            }
            self._write("ws_tickets.json", data)
        return ticket

    async def consume_ws_ticket(self, session_id: str, ticket: str) -> bool:
        digest = _hash_token(ticket or "")
        with self._lock:
            sessions = self._read("sessions.json")
            session = sessions.get(session_id)
            if not session or session.get("revoked_at") or _idle(session.get("last_active")):
                return False
            data = self._read("ws_tickets.json")
            row = data.get(digest)
            if not row or row.get("used") or row.get("session_id") != session_id:
                return False
            expires = _parse_time(row.get("expires_at"))
            if not expires or expires <= _now():
                return False
            row["used"] = True
            data[digest] = row
            self._write("ws_tickets.json", data)
        return True

    async def revoke_session(self, session_id: str) -> None:
        with self._lock:
            data = self._read("sessions.json")
            if session_id in data:
                data[session_id]["revoked_at"] = _iso()
                self._write("sessions.json", data)

    async def delete_session(self, session_id: str) -> None:
        with self._lock:
            sessions = self._read("sessions.json")
            sessions.pop(session_id, None)
            self._write("sessions.json", sessions)
            memory = self._read("session_memory.json")
            memory.pop(session_id, None)
            self._write("session_memory.json", memory)
            watches = self._read("watches.json")
            watches["watches"] = [
                item for item in watches.get("watches", []) if item.get("session_id") != session_id
            ]
            self._write("watches.json", watches)
            alerts = self._read("alerts.json")
            alerts["alerts"] = [
                item for item in alerts.get("alerts", []) if item.get("session_id") != session_id
            ]
            self._write("alerts.json", alerts)
            runs = self._read("agent_runs.json")
            runs.pop(session_id, None)
            self._write("agent_runs.json", runs)
            plans = self._read("itineraries.json")
            self._write("itineraries.json", {
                key: value for key, value in plans.items() if value.get("session_id") != session_id
            })
            tickets = self._read("ws_tickets.json")
            self._write("ws_tickets.json", {
                key: value for key, value in tickets.items() if value.get("session_id") != session_id
            })

    async def remember(self, session_id: str, role: str, content: str, meta: dict | None = None):
        with self._lock:
            data = self._read("session_memory.json")
            turns = data.get(session_id, [])
            turns.append({
                "role": role,
                "content": (content or "")[:4000],
                "meta": meta or {},
                "at": _iso(),
            })
            data[session_id] = turns[-24:]
            self._write("session_memory.json", data)

    async def recent(self, session_id: str, limit: int = 8) -> list[dict]:
        data = self._read("session_memory.json")
        return data.get(session_id, [])[-limit:]

    async def last_focus(self, session_id: str) -> dict | None:
        for turn in reversed(await self.recent(session_id, 12)):
            focus = (turn.get("meta") or {}).get("focus")
            if focus:
                return focus
        return None

    async def add_watch(self, watch: dict):
        key = (watch.get("session_id"), watch.get("beach_id"))
        with self._lock:
            data = self._read("watches.json")
            items = data.get("watches", [])
            kept = []
            previous = None
            for item in items:
                if (item.get("session_id"), item.get("beach_id")) == key:
                    previous = item
                else:
                    kept.append(item)
            merged = {**(previous or {}), **watch, "updated_at": _iso()}
            if not merged.get("itinerary_id") and previous and previous.get("itinerary_id"):
                merged["itinerary_id"] = previous["itinerary_id"]
            session_items = [item for item in kept if item.get("session_id") == watch.get("session_id")]
            others = [item for item in kept if item.get("session_id") != watch.get("session_id")]
            session_items.insert(0, merged)
            data["watches"] = (session_items[:8] + others)[:48]
            self._write("watches.json", data)

    async def list_watches(self) -> list[dict]:
        return self._read("watches.json").get("watches", [])

    async def update_watch(self, session_id: str, beach_id: str, **fields):
        allowed = {"last_sig", "last_score", "persona", "itinerary_id"}
        fields = {key: value for key, value in fields.items() if key in allowed}
        with self._lock:
            data = self._read("watches.json")
            for item in data.get("watches", []):
                if item.get("session_id") == session_id and item.get("beach_id") == beach_id:
                    item.update(fields)
                    item["updated_at"] = _iso()
            self._write("watches.json", data)

    async def save_itinerary(self, itinerary: dict) -> dict:
        with self._lock:
            data = self._read("itineraries.json")
            data[itinerary["id"]] = itinerary
            self._write("itineraries.json", data)
        return itinerary

    async def get_itinerary(self, itinerary_id: str) -> dict | None:
        return self._read("itineraries.json").get(itinerary_id)

    async def list_itineraries(self, session_id: str) -> list[dict]:
        rows = [
            row for row in self._read("itineraries.json").values()
            if row.get("user_id") == session_id or row.get("session_id") == session_id
        ]
        rows.sort(key=lambda row: row.get("created_at", ""), reverse=True)
        return rows

    async def update_itinerary(self, itinerary_id: str, mutator):
        with self._lock:
            data = self._read("itineraries.json")
            updated = mutator(data.get(itinerary_id))
            if updated is None:
                return None
            data[itinerary_id] = updated
            self._write("itineraries.json", data)
            return updated

    async def record_alert(self, session_id: str, beach_id: str, signature: str, severity: str, message: str, score) -> bool:
        with self._lock:
            data = self._read("alerts.json")
            items = data.get("alerts", [])
            for item in items:
                if item.get("session_id") == session_id and item.get("beach_id") == beach_id and item.get("signature") == signature:
                    return False
            items.insert(0, {
                "session_id": session_id,
                "beach_id": beach_id,
                "signature": signature,
                "severity": severity,
                "message": message[:500],
                "score": score,
                "created_at": _iso(),
            })
            data["alerts"] = items[:200]
            self._write("alerts.json", data)
        return True

    async def list_alerts(self, session_id: str) -> list[dict]:
        return [item for item in self._read("alerts.json").get("alerts", []) if item.get("session_id") == session_id]

    async def record_agent(self, session_id: str, agent: str, status: str, summary: str):
        with self._lock:
            data = self._read("agent_runs.json")
            rows = data.get(session_id, [])
            rows.append({"agent": agent, "status": status, "summary": (summary or "")[:300], "at": _iso()})
            data[session_id] = rows[-80:]
            self._write("agent_runs.json", data)

    async def agent_history(self, session_id: str) -> list[dict]:
        return self._read("agent_runs.json").get(session_id, [])

    async def save_baseline(self, beach_id: str, wave_m: float | None, payload: dict):
        with self._lock:
            data = self._read("baselines.json")
            data[beach_id] = {"wave_m": wave_m, "payload": payload, "fetched_at": _iso()}
            self._write("baselines.json", data)

    async def get_baseline(self, beach_id: str) -> dict | None:
        return self._read("baselines.json").get(beach_id)

    async def try_lease(self, holder: str, seconds: int) -> bool:
        with self._lock:
            data = self._read("lease.json")
            expires = data.get("expires_at")
            current = data.get("holder")
            if expires and current and current != holder:
                try:
                    if datetime.fromisoformat(expires) > _now():
                        return False
                except ValueError:
                    pass
            data = {"holder": holder, "expires_at": (_now() + timedelta(seconds=seconds)).isoformat()}
            self._write("lease.json", data)
        return True

    async def publish_event(self, event: dict):
        logger.info("File store cannot fan out %s to another process", event.get("type"))


class PostgresStore:
    kind = "postgres"

    def __init__(self, pool):
        self.pool = pool

    async def migrate(self):
        folder = os.path.join(os.path.dirname(__file__), "..", "db", "migrations")
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                # API and sentinel can bootstrap the same new database together.
                # IF NOT EXISTS alone cannot prevent PostgreSQL catalog races.
                await conn.execute("SELECT pg_advisory_xact_lock($1::bigint)", 0x53484F5245434153)
                for name in ("003_operations.sql", "004_itinerary_proposals.sql", "005_session_controls.sql"):
                    with open(os.path.join(folder, name), encoding="utf-8") as handle:
                        sql = handle.read()
                    for statement in _split_sql(sql):
                        await conn.execute(statement)
        logger.info("Operations schema is ready")

    async def create_session(self) -> dict:
        session_id = str(uuid.uuid4())
        token = secrets.token_urlsafe(32)
        async with self.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO sessions (id, token_hash) VALUES ($1, $2)",
                session_id, _hash_token(token),
            )
        return {"session_id": session_id, "token": token}

    async def session_ok(self, session_id: str, token: str) -> bool:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT token_hash, last_active, revoked_at FROM sessions WHERE id = $1",
                session_id,
            )
            if not row or row["revoked_at"] is not None or _idle(row["last_active"]):
                return False
            if not _tokens_match(row["token_hash"], token):
                return False
            await conn.execute("UPDATE sessions SET last_active = NOW() WHERE id = $1", session_id)
        return True

    async def issue_ws_ticket(self, session_id: str, token: str) -> str | None:
        if not await self.session_ok(session_id, token):
            return None
        ticket = secrets.token_urlsafe(24)
        async with self.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO ws_tickets (ticket_hash, session_id, expires_at) VALUES ($1, $2, NOW() + INTERVAL '60 seconds')",
                _hash_token(ticket), session_id,
            )
        return ticket

    async def consume_ws_ticket(self, session_id: str, ticket: str) -> bool:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                """UPDATE ws_tickets SET used_at = NOW()
                   WHERE ticket_hash = $1 AND session_id = $2 AND used_at IS NULL AND expires_at > NOW()
                     AND EXISTS (
                       SELECT 1 FROM sessions
                       WHERE id = $2 AND revoked_at IS NULL
                         AND last_active > NOW() - INTERVAL '14 days'
                     )
                   RETURNING ticket_hash""",
                _hash_token(ticket or ""), session_id,
            )
        return row is not None

    async def revoke_session(self, session_id: str) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE sessions SET revoked_at = NOW() WHERE id = $1 AND revoked_at IS NULL",
                session_id,
            )

    async def delete_session(self, session_id: str) -> None:
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                for table in ("alerts", "watches", "agent_runs", "messages", "itineraries", "ws_tickets"):
                    await conn.execute(f"DELETE FROM {table} WHERE session_id = $1", session_id)
                await conn.execute("DELETE FROM sessions WHERE id = $1", session_id)

    async def remember(self, session_id: str, role: str, content: str, meta: dict | None = None):
        async with self.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO messages (session_id, role, content, meta) VALUES ($1, $2, $3, $4::jsonb)",
                session_id, role, (content or "")[:4000], json.dumps(meta or {}),
            )

    async def recent(self, session_id: str, limit: int = 8) -> list[dict]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """SELECT role, content, meta, created_at FROM messages
                   WHERE session_id = $1 ORDER BY id DESC LIMIT $2""",
                session_id, limit,
            )
        turns = []
        for row in reversed(rows):
            meta = row["meta"]
            if isinstance(meta, str):
                meta = json.loads(meta)
            turns.append({
                "role": row["role"],
                "content": row["content"],
                "meta": meta or {},
                "at": row["created_at"].isoformat(),
            })
        return turns

    async def last_focus(self, session_id: str) -> dict | None:
        for turn in reversed(await self.recent(session_id, 12)):
            focus = (turn.get("meta") or {}).get("focus")
            if focus:
                return focus
        return None

    async def add_watch(self, watch: dict):
        async with self.pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO watches
                   (session_id, beach_id, name, state, lat, lon, persona, itinerary_id, updated_at)
                   VALUES ($1, $2, $3, $4, $5, $6, $7, $8, NOW())
                   ON CONFLICT (session_id, beach_id) DO UPDATE SET
                     name = EXCLUDED.name,
                     state = EXCLUDED.state,
                     lat = EXCLUDED.lat,
                     lon = EXCLUDED.lon,
                     persona = EXCLUDED.persona,
                     itinerary_id = COALESCE(EXCLUDED.itinerary_id, watches.itinerary_id),
                     updated_at = NOW()""",
                watch.get("session_id"), watch.get("beach_id"), watch.get("name"),
                watch.get("state"), watch.get("lat"), watch.get("lon"),
                watch.get("persona") or "swim", watch.get("itinerary_id"),
            )

    async def list_watches(self) -> list[dict]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """SELECT session_id, beach_id, name, state, lat, lon, persona,
                          itinerary_id, last_sig, last_score
                   FROM watches ORDER BY updated_at DESC LIMIT 48"""
            )
        return [dict(row) for row in rows]

    async def update_watch(self, session_id: str, beach_id: str, **fields):
        allowed = {"last_sig", "last_score", "persona", "itinerary_id"}
        fields = {key: value for key, value in fields.items() if key in allowed}
        if not fields:
            return
        assignments = []
        values = []
        for key, value in fields.items():
            values.append(value)
            assignments.append(f"{key} = ${len(values)}")
        values.extend([session_id, beach_id])
        sql = (
            f"UPDATE watches SET {', '.join(assignments)}, updated_at = NOW() "
            f"WHERE session_id = ${len(values) - 1} AND beach_id = ${len(values)}"
        )
        async with self.pool.acquire() as conn:
            await conn.execute(sql, *values)

    def _itinerary_from_row(self, row) -> dict:
        days = row["days"]
        mutations = row["mutations"]
        if isinstance(days, str):
            days = json.loads(days)
        if isinstance(mutations, str):
            mutations = json.loads(mutations)
        return {
            "id": row["id"],
            "user_id": row["session_id"],
            "session_id": row["session_id"],
            "title": row["title"],
            "destination": row["destination"],
            "status": row["status"],
            "days": days,
            "days_count": row["days_count"],
            "mutations": mutations or [],
            "last_hazard_sig": row["last_hazard_sig"],
            "pending_proposal": _json_field(row, "pending_proposal"),
            "versions": _json_field(row, "versions") or [],
            "auto_apply": bool(row["auto_apply"]) if "auto_apply" in row.keys() else False,
            "created_at": row["created_at"].isoformat(),
        }

    async def save_itinerary(self, itinerary: dict) -> dict:
        session_id = itinerary.get("session_id") or itinerary.get("user_id")
        async with self.pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO itineraries
                   (id, session_id, title, destination, status, days, days_count, mutations, last_hazard_sig)
                   VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7, $8::jsonb, $9)
                   ON CONFLICT (id) DO UPDATE SET
                     status = EXCLUDED.status,
                     days = EXCLUDED.days,
                     mutations = EXCLUDED.mutations,
                     last_hazard_sig = EXCLUDED.last_hazard_sig,
                     updated_at = NOW()""",
                itinerary["id"], session_id, itinerary["title"], itinerary["destination"],
                itinerary.get("status") or "active", json.dumps(itinerary.get("days") or []),
                itinerary.get("days_count") or len(itinerary.get("days") or []),
                json.dumps(itinerary.get("mutations") or []), itinerary.get("last_hazard_sig"),
            )
        itinerary["user_id"] = session_id
        itinerary["session_id"] = session_id
        return itinerary

    async def get_itinerary(self, itinerary_id: str) -> dict | None:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM itineraries WHERE id = $1", itinerary_id)
        return self._itinerary_from_row(row) if row else None

    async def list_itineraries(self, session_id: str) -> list[dict]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM itineraries WHERE session_id = $1 ORDER BY created_at DESC",
                session_id,
            )
        return [self._itinerary_from_row(row) for row in rows]

    async def update_itinerary(self, itinerary_id: str, mutator):
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                row = await conn.fetchrow(
                    "SELECT * FROM itineraries WHERE id = $1 FOR UPDATE",
                    itinerary_id,
                )
                current = self._itinerary_from_row(row) if row else None
                updated = mutator(current)
                if updated is None or row is None:
                    return None
                pending = updated.get("pending_proposal")
                await conn.execute(
                    """UPDATE itineraries
                       SET status = $2, days = $3::jsonb, mutations = $4::jsonb,
                           last_hazard_sig = $5, pending_proposal = $6::jsonb,
                           versions = $7::jsonb, auto_apply = $8, updated_at = NOW()
                       WHERE id = $1""",
                    itinerary_id, updated.get("status") or "active",
                    json.dumps(updated.get("days") or []),
                    json.dumps(updated.get("mutations") or []),
                    updated.get("last_hazard_sig"),
                    None if pending is None else json.dumps(pending),
                    json.dumps(updated.get("versions") or []),
                    bool(updated.get("auto_apply")),
                )
        return updated

    async def record_alert(self, session_id: str, beach_id: str, signature: str, severity: str, message: str, score) -> bool:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                """INSERT INTO alerts (session_id, beach_id, signature, severity, message, score)
                   VALUES ($1, $2, $3, $4, $5, $6)
                   ON CONFLICT (session_id, beach_id, signature) DO NOTHING
                   RETURNING id""",
                session_id, beach_id, signature, severity, message[:500], score,
            )
        return row is not None

    async def list_alerts(self, session_id: str) -> list[dict]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """SELECT beach_id, signature, severity, message, score, created_at
                   FROM alerts WHERE session_id = $1 ORDER BY id DESC LIMIT 50""",
                session_id,
            )
        return [dict(row) for row in rows]

    async def record_agent(self, session_id: str, agent: str, status: str, summary: str):
        async with self.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO agent_runs (session_id, agent, status, summary) VALUES ($1, $2, $3, $4)",
                session_id, agent, status, (summary or "")[:300],
            )

    async def agent_history(self, session_id: str) -> list[dict]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """SELECT agent, status, summary, created_at FROM agent_runs
                   WHERE session_id = $1 ORDER BY id ASC""",
                session_id,
            )
        return [
            {"agent": row["agent"], "status": row["status"], "summary": row["summary"], "at": row["created_at"].isoformat()}
            for row in rows
        ]

    async def save_baseline(self, beach_id: str, wave_m: float | None, payload: dict):
        async with self.pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO forecast_baselines (beach_id, wave_m, payload, fetched_at)
                   VALUES ($1, $2, $3::jsonb, NOW())
                   ON CONFLICT (beach_id) DO UPDATE SET
                     wave_m = EXCLUDED.wave_m, payload = EXCLUDED.payload, fetched_at = NOW()""",
                beach_id, wave_m, json.dumps(payload),
            )

    async def get_baseline(self, beach_id: str) -> dict | None:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT wave_m, payload, fetched_at FROM forecast_baselines WHERE beach_id = $1",
                beach_id,
            )
        if not row:
            return None
        payload = row["payload"]
        if isinstance(payload, str):
            payload = json.loads(payload)
        return {"wave_m": row["wave_m"], "payload": payload or {}, "fetched_at": row["fetched_at"].isoformat()}

    async def try_lease(self, holder: str, seconds: int) -> bool:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                """INSERT INTO worker_lease (id, holder, expires_at)
                   VALUES ('sentinel', $1, NOW() + ($2 || ' seconds')::interval)
                   ON CONFLICT (id) DO UPDATE SET
                     holder = EXCLUDED.holder,
                     expires_at = EXCLUDED.expires_at
                   WHERE worker_lease.expires_at < NOW() OR worker_lease.holder = $1
                   RETURNING holder""",
                holder, str(int(seconds)),
            )
        return row is not None

    async def publish_event(self, event: dict):
        payload = json.dumps(event)[:7000]
        async with self.pool.acquire() as conn:
            await conn.execute("SELECT pg_notify('shorecast_events', $1)", payload)


def get_store():
    global _STORE
    if _STORE is None:
        _STORE = FileStore(data_dir())
    return _STORE


def set_store(store):
    global _STORE
    _STORE = store


def reset_store():
    global _STORE
    _STORE = None


async def init_store():
    from config import get_settings
    from db.connection import get_pool

    settings = get_settings()
    mode = (settings.persistence or "auto").lower()
    pool = get_pool()
    if mode in ("auto", "postgres") and pool is not None:
        store = PostgresStore(pool)
        try:
            await store.migrate()
            set_store(store)
            logger.info("Persistence: postgres")
            return store
        except Exception as exc:
            logger.error("Postgres schema setup failed: %s", exc)
            if mode == "postgres":
                raise
    if mode == "postgres":
        logger.error("PERSISTENCE=postgres but the database pool is not available")
    store = FileStore(data_dir())
    set_store(store)
    logger.warning("Persistence: file directory %s", store.directory)
    return store
