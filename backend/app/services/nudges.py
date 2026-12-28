"""Calling a reader back with the question that waits for them. Only on a device that agreed, a few times at most, and never at night.

The app says when it was put away and when it was opened again. A schedule calls `run` every quarter of an hour (vercel.json).
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.clock import utcnow
from app.db.pool import transaction
from app.db.repos import books, users
from app.db.repos import nudges as repo
from app.domain.nudges import awake, lifetime, next_call
from app.services import hooks, push

log = logging.getLogger("cogni.nudges")

AT_ONCE = 40
TITLES = ("{book} left you a question", "Still curious about {book}?", "One last question from {book}")


async def presence(user: dict[str, Any], away: bool) -> None:
    """Opening the app cancels what was planned. Putting it away plans the next call, and has the question written while the context is fresh."""
    async with transaction() as conn:
        if not away:
            await repo.cancel(conn, user["id"])
            return
        book_id = await _plan(conn, user)
    if book_id:  # a book they let go or put aside isn't worth a question until they take it up again
        await hooks.prepare(user, book_id)


async def finished_reading(user: dict[str, Any]) -> None:
    """Plan a call as soon as a part is finished, for a phone that dies before the app can say it was put away."""
    async with transaction() as conn:
        await _plan(conn, user)


async def _plan(conn: repo.Conn, user: dict[str, Any]) -> str | None:
    read = await repo.readings(conn, user["id"])
    if not read:
        return None
    last, before = read[-1], await repo.get(conn, user["id"])
    sent = before["sent"] if before and before["session_id"] == last["id"] else 0
    due = next_call(sent, utcnow(), [r["created_at"] for r in read], user["tz"])
    await repo.plan(conn, user["id"], last["id"], sent, due)
    book = await books.get(conn, user["id"], last["book_id"])
    return str(book["id"]) if book and book["status"] == "reading" else None


async def add_device(user: dict[str, Any], endpoint: str, p256dh: str, auth: str) -> None:
    """Nothing is sent now: the first thing this device hears from us is a question. One that can't be reached is forgotten then."""
    push.check(endpoint, p256dh, auth)
    async with transaction() as conn:
        await repo.add_device(conn, user["id"], endpoint, p256dh, auth)


async def remove_device(user: dict[str, Any], endpoint: str) -> None:
    async with transaction() as conn:
        await repo.forget_device(conn, user["id"], endpoint)


async def run() -> int:
    """Everyone whose call is due. Returns how many got one."""
    async with transaction() as conn:
        due = await repo.take_due(conn, utcnow(), AT_ONCE)
    slots = asyncio.Semaphore(5)

    async def one(call: dict[str, Any]) -> bool:
        async with slots:
            try:
                return await _call(call)
            except Exception as e:  # noqa: BLE001 - one reader's trouble must not cost the others their call
                log.error("nudge failed: %s", type(e).__name__)
                return False
    return sum(await asyncio.gather(*(one(c) for c in due)))


async def _call(call: dict[str, Any]) -> bool:
    now = utcnow()
    async with transaction() as conn:
        user, read = await users.get(conn, call["user_id"]), await repo.readings(conn, call["user_id"])
        book = await books.get(conn, call["user_id"], call["book_id"])
        if user is None or book is None or not read or read[-1]["id"] != call["session_id"]:
            return False  # they have read on
        if book["status"] != "reading":  # put aside. If they take it up again, no call was used
            await repo.plan(conn, user["id"], call["session_id"], call["sent"] - 1, None)
            return False
        if (morning := awake(now, user["tz"])) != now:
            await repo.plan(conn, user["id"], call["session_id"], call["sent"] - 1, morning)
            return False
    pick = await hooks.for_call(user, book["id"], first=call["sent"] == 1)
    if pick is None:
        if await hooks.still_unwritten(user, book["id"]):  # the AI was away. No call was used, and one try a day is enough
            async with transaction() as conn:
                await repo.plan(conn, user["id"], call["session_id"], call["sent"] - 1, next_call(call["sent"], now, [r["created_at"] for r in read], user["tz"]))
        return False
    message = {"title": TITLES[min(call["sent"], len(TITLES)) - 1].format(book=book["title"]), "body": pick["question"], "url": "/?asked"}
    async with transaction() as conn:
        devices = await repo.devices(conn, user["id"])
    results = await asyncio.gather(*(push.send(d, message, lifetime(now, user["tz"])) for d in devices))
    async with transaction() as conn:
        for d, ok in zip(devices, results, strict=True):
            if ok is None:
                await repo.forget_device(conn, user["id"], d["endpoint"])
        await repo.plan(conn, user["id"], call["session_id"], call["sent"], next_call(call["sent"], now, [r["created_at"] for r in read], user["tz"]))
    return any(results)
