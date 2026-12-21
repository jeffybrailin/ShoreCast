import asyncio
import uuid
from urllib.parse import urlsplit

import asyncpg
import pytest

from config import get_settings
from persistence.store import PostgresStore


@pytest.mark.asyncio
async def test_concurrent_postgres_startup_installs_operations_schema_once():
    dsn = get_settings().database_url
    if urlsplit(dsn).hostname not in {"127.0.0.1", "::1", "localhost"}:
        pytest.skip("isolated concurrent bootstrap requires loopback Postgres")
    try:
        setup = await asyncpg.connect(dsn, timeout=3)
    except (OSError, TimeoutError):
        pytest.skip("Postgres is not running")
    schema = f"wp17_startup_{uuid.uuid4().hex}"
    pool = None
    try:
        await setup.execute(f'CREATE SCHEMA "{schema}"')
        pool = await asyncpg.create_pool(
            dsn, min_size=8, max_size=8, server_settings={"search_path": schema}
        )
        outcomes = await asyncio.gather(
            *(PostgresStore(pool).migrate() for _ in range(8)),
            return_exceptions=True,
        )
        assert outcomes == [None] * 8
        store = PostgresStore(pool)
        session = await store.create_session()
        assert await store.session_ok(session["session_id"], session["token"])
        ticket = await store.issue_ws_ticket(session["session_id"], session["token"])
        assert await store.consume_ws_ticket(session["session_id"], ticket)
        assert not await store.consume_ws_ticket(session["session_id"], ticket)

        cols = await setup.fetch(
            """
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = $1 AND table_name = 'itineraries'
            """,
            schema,
        )
        assert {"pending_proposal", "versions", "auto_apply"} <= {
            col["column_name"] for col in cols
        }
    finally:
        if pool is not None:
            await pool.close()
        await setup.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        await setup.close()
