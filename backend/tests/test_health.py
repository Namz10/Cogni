import json

import pytest
from fastapi.testclient import TestClient

from app import config
from app.db import pool
from app.main import app

SECRET = "sk_test_must_never_appear"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", SECRET)
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setattr(pool, "_pool", None)  # other tests in this process may have opened one
    config.get_settings.cache_clear()
    yield TestClient(app)
    config.get_settings.cache_clear()


def test_health_reports_missing_database_without_leaking_the_key(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 503
    assert r.json() == {"env": "development", "db": "not_configured", "db_ms": None, "sarvam_key_configured": True}
    assert SECRET not in json.dumps(r.json()) + str(r.headers)


async def test_health_notices_missing_tables(new_client, query):
    c = await new_client(None)
    r = await c.get("/health")
    assert (r.status_code, r.json()["db"]) == (200, "ok")
    await query("ALTER TABLE schema_migrations RENAME TO hidden")
    try:
        r = await c.get("/health")
    finally:
        await query("ALTER TABLE hidden RENAME TO schema_migrations")
    assert (r.status_code, r.json()["db"]) == (503, "not_migrated")


def test_settings_repr_hides_secrets(client):
    assert SECRET not in repr(config.get_settings())


def test_cassettes_are_refused_in_production(monkeypatch):
    monkeypatch.setenv("ENV", "production")
    monkeypatch.setenv("CASSETTE", "replay")
    config.get_settings.cache_clear()
    with pytest.raises(RuntimeError):
        config.get_settings()
    config.get_settings.cache_clear()
