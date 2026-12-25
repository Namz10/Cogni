from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import health
from app.config import get_settings
from app.db.pool import close_pool


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await close_pool()


_docs = None if get_settings().is_production else "/api/docs"
app = FastAPI(title="Cogni", lifespan=lifespan, docs_url=_docs, redoc_url=None,
              openapi_url="/api/openapi.json" if _docs else None)
app.include_router(health.router, prefix="/api/v1")
