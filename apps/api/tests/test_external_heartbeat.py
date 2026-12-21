import json
from datetime import datetime, timedelta, timezone

import pytest
from cache import sentinel_heartbeat as heartbeat


class TestRedis:
    __test__ = False

    def __init__(self):
        self.rows = {}

    async def setex(self, key, ttl, value):
        self.rows[key] = value
        assert ttl > 600

    async def get(self, key):
        return self.rows.get(key)


@pytest.mark.asyncio
async def test_external_pass_is_shared_and_retains_last_success_on_failure(monkeypatch):
    client = TestRedis()
    monkeypatch.setattr(heartbeat, "get_redis", lambda: client)
    assert (await heartbeat.external_worker_status(600))["state"] == "unavailable"

    last = datetime.now(timezone.utc).isoformat()
    await heartbeat.record_external_pass(last_success=last, failed=False, interval=600)
    status = await heartbeat.external_worker_status(600)
    assert status["running"] and status["last_success"] == last and status["source"] == "redis"

    await heartbeat.record_external_pass(last_success=last, failed=True, interval=600)
    status = await heartbeat.external_worker_status(600)
    assert not status["running"] and status["state"] == "failed" and status["last_success"] == last


@pytest.mark.asyncio
async def test_stale_corrupt_or_disconnected_worker_never_reads_as_running(monkeypatch):
    client = TestRedis()
    monkeypatch.setattr(heartbeat, "get_redis", lambda: client)
    old = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    client.rows[heartbeat._key()] = json.dumps({"observed_at": old, "last_success": old, "failed": False})
    assert (await heartbeat.external_worker_status(600))["state"] == "stale"
    client.rows[heartbeat._key()] = "{"
    assert (await heartbeat.external_worker_status(600))["state"] == "unavailable"
    monkeypatch.setattr(heartbeat, "get_redis", lambda: None)
    assert not (await heartbeat.external_worker_status(600))["running"]
