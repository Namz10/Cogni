from __future__ import annotations

import logging
import time

from fastapi import APIRouter, Response
from psycopg.errors import UndefinedTable
from pydantic import BaseModel

from app.config import get_settings
from app.db.migrate import expected
from app.db.pool import DatabaseNotConfigured, get_pool

router = APIRouter()
log = logging.getLogger("cogni.health")


class Health(BaseModel):
    env: str
    db: str
    db_ms: int | None
    sarvam_key_configured: bool


@router.get("/health")
async def health(response: Response) -> Health:
    settings = get_settings()
    db_ms = None
    try:
        pool = await get_pool()
        async with pool.connection() as conn:
            start = time.perf_counter()
            await conn.execute("SELECT 1")
            db_ms = round((time.perf_counter() - start) * 1000)
            done = {r["name"] for r in await (await conn.execute("SELECT name FROM schema_migrations")).fetchall()}
        db = "ok" if done.issuperset(expected()) else "not_migrated"
    except UndefinedTable:
        db = "not_migrated"
    except DatabaseNotConfigured:
        db = "not_configured"
    except Exception as exc:  # noqa: BLE001 - health reports failure, never details
        log.warning("health check: database unavailable (%s)", type(exc).__name__)
        db = "unavailable"
    if db != "ok":
        response.status_code = 503
    response.headers["Cache-Control"] = "no-store"
    return Health(env=settings.env, db=db, db_ms=db_ms, sarvam_key_configured=bool(settings.sarvam_api_key))
