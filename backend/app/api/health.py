from __future__ import annotations

import logging

from fastapi import APIRouter, Response
from pydantic import BaseModel

from app.config import get_settings
from app.db.pool import DatabaseNotConfigured, get_pool

router = APIRouter()
log = logging.getLogger("cogni.health")


class Health(BaseModel):
    env: str
    db: str
    sarvam_key_configured: bool


@router.get("/health")
async def health(response: Response) -> Health:
    settings = get_settings()
    try:
        pool = await get_pool()
        async with pool.connection() as conn:
            await conn.execute("SELECT 1")
        db = "ok"
    except DatabaseNotConfigured:
        db = "not_configured"
    except Exception as exc:  # noqa: BLE001 - health reports failure, never details
        log.warning("health check: database unavailable (%s)", type(exc).__name__)
        db = "unavailable"
    if db != "ok":
        response.status_code = 503
    response.headers["Cache-Control"] = "no-store"
    return Health(env=settings.env, db=db, sarvam_key_configured=bool(settings.sarvam_api_key))
