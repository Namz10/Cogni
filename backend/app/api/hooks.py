"""The question that waits, and calling a reader back with it."""

from __future__ import annotations

import hmac
from typing import Annotated, Any

from fastapi import APIRouter, Header

from app.api.deps import Reader
from app.api.schemas import DeviceIn, DeviceOut, Hook, HookSeenIn, PresenceIn, PushKey
from app.config import get_settings
from app.errors import AppError
from app.services import capture, hooks, nudges, push

router = APIRouter()


@router.post("/books/{book_id}/hook", response_model=Hook | None)
async def hook(book_id: str, user: Reader) -> dict[str, Any] | None:
    """Usually written already, when the reader left. Otherwise this takes a few seconds."""
    return await hooks.fetch(user, book_id)


@router.post("/books/{book_id}/hook/seen", status_code=204)
async def hook_seen(book_id: str, body: HookSeenIn, user: Reader) -> None:
    await hooks.seen(user, book_id, body.after_page, body.n, body.guess)


@router.post("/presence", status_code=204)
async def presence(body: PresenceIn, user: Reader) -> None:
    await nudges.presence(user, body.away)


@router.get("/push/key", response_model=PushKey)
async def push_key() -> dict[str, str]:
    return {"key": push.public_key()}


@router.post("/push/devices", status_code=204)
async def add_device(body: DeviceIn, user: Reader) -> None:
    await nudges.add_device(user, body.endpoint, body.p256dh, body.auth)


@router.post("/push/devices/forget", status_code=204)
async def forget_device(body: DeviceOut, user: Reader) -> None:
    await nudges.remove_device(user, body.endpoint)


@router.get("/nudges/run")
async def run(authorization: Annotated[str, Header()] = "") -> dict[str, int]:
    """Called by the schedule in vercel.json. Vercel sends CRON_SECRET with it."""
    secret = get_settings().cron_secret
    if not secret or not hmac.compare_digest(authorization.encode(), f"Bearer {secret}".encode()):
        raise AppError(401, "not_signed_in", "Only the schedule can do this.")
    called = await nudges.run()
    await capture.clean_up()
    return {"called": called}
