from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response

from app import errors
from app.api import accounts, capture, doubts, health, hooks, loop, shelf, talks, vault
from app.api.schemas import ErrorResponse
from app.config import get_settings
from app.db.pool import close_pool


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await close_pool()


_docs = None if get_settings().is_production else "/api/docs"
app = FastAPI(title="Cogni", lifespan=lifespan, docs_url=_docs, redoc_url=None,
              openapi_url="/api/openapi.json" if _docs else None)
errors.install(app)


@app.middleware("http")
async def guard(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    # Another site can submit a form here, but cannot add this header without a CORS preflight we never allow.
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("x-cogni-request") != "1":
        return errors.error_response(403, "missing_request_header", "This request didn't come from Cogni.")
    response = await call_next(request)
    response.headers.setdefault("Cache-Control", "no-store")
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


_errors = {code: {"model": ErrorResponse} for code in (401, 402, 403, 404, 409, 413, 415, 422, 429, 503)}
app.include_router(health.router, prefix="/api/v1")
app.include_router(accounts.router, prefix="/api/v1", responses=_errors)  # type: ignore[arg-type]
app.include_router(capture.router, prefix="/api/v1", responses=_errors)  # type: ignore[arg-type]
for more in (loop.router, vault.router, talks.router, doubts.router, hooks.router):
    app.include_router(more, prefix="/api/v1", responses=_errors)  # type: ignore[arg-type]
app.include_router(shelf.router, prefix="/api/v1", responses=_errors)  # type: ignore[arg-type]
