"""Database tests run on real Postgres, in a throwaway schema made and dropped by this process.

By default that is a local server started from the pgserver package, which is quick. Set COGNI_TEST_DB=neon to
use DATABASE_URL_DIRECT instead: slower, but the same database as production. Do that before finishing a phase.
"""

import asyncio
import os
import subprocess
import secrets
import sys
import time
import uuid
from pathlib import Path
from urllib.parse import quote

import httpx
import psycopg
import pytest
from psycopg import sql

from app import config
from app.db import pool as pool_module
from app.db.migrate import expected, migrate

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


@pytest.fixture(scope="session")
def server_url():
    if os.environ.get("COGNI_TEST_DB") == "neon":
        yield config.get_settings().database_url_direct or pytest.fail("DATABASE_URL_DIRECT is not set")
        return
    import pgserver

    # All workers share one server. It stops when the last of them leaves.
    for attempt in range(6):
        try:
            server = pgserver.get_server(Path(__file__).parents[2] / "scratch" / "pgtest", cleanup_mode="stop")
            break
        except (AssertionError, subprocess.TimeoutExpired):  # on a slow machine it is still starting when the package gives up
            if attempt == 5:
                raise
            time.sleep(10)
    yield server.get_uri()
    server.cleanup()


@pytest.fixture(scope="session")
def test_url(server_url):
    base = server_url
    schema = f"test_{uuid.uuid4().hex}"
    with psycopg.connect(base, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
    try:
        # Only the test schema is on the path, so a missing table fails instead of reaching real data.
        yield f"{base}{'&' if '?' in base else '?'}options={quote(f'-csearch_path={schema}')}"
    finally:
        with psycopg.connect(base, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


@pytest.fixture(scope="session")
async def database(test_url):
    patch = pytest.MonkeyPatch()
    patch.setenv("DATABASE_URL", test_url)
    patch.setenv("DATABASE_URL_DIRECT", test_url)
    patch.setenv("SARVAM_API_KEY", "test-key-not-real")
    patch.setenv("CASSETTE", "off")
    patch.setenv("ENV", "development")
    config.get_settings.cache_clear()
    assert migrate(test_url) == expected()
    yield await pool_module.get_pool()
    await pool_module.close_pool()
    patch.undo()
    config.get_settings.cache_clear()


@pytest.fixture
def env(database, monkeypatch):
    """Change settings for one test."""
    def change(**values):
        for k, v in values.items():
            monkeypatch.setenv(k, str(v))
        config.get_settings.cache_clear()
    yield change
    monkeypatch.undo()
    config.get_settings.cache_clear()


@pytest.fixture
async def query(database):
    async def run(statement, params=()):
        async with database.connection() as conn:
            cur = await conn.execute(statement, params)
            return await cur.fetchall() if cur.description else None
    return run


@pytest.fixture
async def new_client(database):
    from app.main import app

    clients = []

    async def make(kind="register", **body):
        # A new address each time, so tests don't trip the throttle.
        client = httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test/api/v1",
                                   headers={"X-Cogni-Request": "1", "X-Real-IP": secrets.token_hex(8)})
        clients.append(client)
        if kind == "register":
            body = {"handle": f"r{secrets.token_hex(6)}", "password": secrets.token_urlsafe(12), **body}
        if kind:
            r = await client.post(f"/auth/{kind}", json=body)
            assert r.status_code == 201, r.text
            client.user = r.json()
        return client

    yield make
    for c in clients:
        await c.aclose()
