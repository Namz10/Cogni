"""Talk to Axo: a conversation about a book, where nothing is checked.

It shares no table, route or state with the memory check. From the shelf it takes one thing: the book's title.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from app.agents import axo
from app.db.pool import transaction
from app.db.repos import books
from app.db.repos import talks as repo
from app.domain.text import spoken_language, words
from app.errors import AppError, not_found
from app.sarvam import stt, tts
from app.sarvam.gateway import Caller
from app.services import uploads
from app.services.auth import new_id

REMEMBERED = 30  # turns Axo is reminded of, so a talk of any length costs the same per turn
_SPENT = frozenset({"user_cap_reached", "global_cap_reached", "ai_credits_exhausted"})


def _caller(user: dict[str, Any]) -> Caller:
    return Caller(user["id"], user["is_demo"])


def _as_axo(e: AppError) -> AppError:
    """At the day's limit, Axo says so. What the reader said is already saved."""
    return AppError(e.status, e.code, "I've talked all I can today. Our talk so far is saved, so let's carry on tomorrow.") if e.code in _SPENT else e


async def start(user: dict[str, Any], title: str | None, book_id: str | None) -> dict[str, Any]:
    async with transaction() as conn:
        if book_id:
            book = await books.get(conn, user["id"], book_id)
            if book is None:
                raise not_found("book")
            title = book["title"]
        assert title is not None  # the request needs one or the other
        return {**await repo.start(conn, user["id"], new_id(), title, book_id), "turns": []}


async def everything(user: dict[str, Any]) -> list[dict[str, Any]]:
    async with transaction() as conn:
        return await repo.list_all(conn, user["id"])


async def one(user: dict[str, Any], talk_id: str) -> dict[str, Any]:
    async with transaction() as conn:
        talk = await repo.get(conn, user["id"], talk_id)
        if talk is None:
            raise not_found("talk")
        return {**talk, "turns": await repo.turns(conn, user["id"], talk_id)}


async def forget(user: dict[str, Any], talk_id: str) -> None:
    """Gone for good, with every word in it."""
    async with transaction() as conn:
        if not await repo.forget(conn, user["id"], talk_id):
            raise not_found("talk")


async def hear(user: dict[str, Any], talk_id: str, data: bytes) -> dict[str, Any]:
    """Words for one stretch of speech. Silence is a normal thing to hear in a conversation, so it isn't an error."""
    kind = uploads.check([data], uploads.AUDIO)[0]
    talk = await one(user, talk_id)
    try:
        heard = await stt.transcribe(_caller(user), data, kind, [talk["title"]])
    except AppError as e:
        raise _as_axo(e) from None
    return {"text": heard.text}


async def say(user: dict[str, Any], talk_id: str, n: int, text: str) -> dict[str, Any]:
    """The reader's turn n, and Axo's reply. Sending the same turn again returns the same reply, or tries again if there is none."""
    talk = await one(user, talk_id)
    so_far = talk["turns"]
    if n < len(so_far) and so_far[n]["reply"] is not None:
        return dict(so_far[n])
    if n != len(so_far) - (1 if so_far and so_far[-1]["reply"] is None else 0):
        raise AppError(409, "turn_out_of_order", "This talk has moved on. Open it again to carry on.")
    async with transaction() as conn:
        await repo.say(conn, talk_id, n, text)  # kept before Axo is asked, so a failure loses nothing
    turns = [*((t["said"], t["reply"]) for t in so_far[:n]), (text, None)]
    try:
        reply = await axo.reply(_caller(user), axo.Talk(talk["title"], tuple(turns[-REMEMBERED:])), _language(user, turns))
    except AppError as e:
        raise _as_axo(e) from None
    async with transaction() as conn:
        return {"n": n, "said": text, "reply": await repo.answer(conn, talk_id, n, reply)}


def _language(user: dict[str, Any], turns: list[tuple[str, str | None]]) -> str:
    """The language of what was just said. A word or two, such as "OK", says too little, so then look further back."""
    recent = turns[-1][0]
    if len(words(recent)) < 4:
        recent = " ".join(said for said, _ in turns[-4:])
    return spoken_language(recent, user["speak_lang"])


async def voice(user: dict[str, Any], talk_id: str, n: int) -> AsyncIterator[bytes]:
    """Axo's reply out loud, sent on while it is still being made."""
    turn = next((t for t in (await one(user, talk_id))["turns"] if t["n"] == n and t["reply"]), None)
    if turn is None:
        raise not_found("reply")
    try:
        return await tts.stream(_caller(user), turn["reply"], spoken_language(turn["reply"], user["speak_lang"]))
    except AppError as e:
        raise _as_axo(e) from None
