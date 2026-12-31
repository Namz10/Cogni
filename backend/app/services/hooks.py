"""The question that brings a reader back: about the part they are about to read, never what happens in it.

It is written once for each place they stop at, from the end of what they read, the pages that come next, and what they did in between:
what they said they remembered, what they asked Lumen, what they told Axo. Those three never see each other's records. This service reads
all of them, and nothing flows back.

For the four books that come with Cogni the question of each part is written by hand, with the line that answers it, however many parts later that comes.
For all others a model writes it. The model never gets the next pages or the title. Those pages only decide which question is asked, and hold the line
that answers it. Code checks that nobody the reader hasn't met is named, and Prism that nothing is taken for granted that they haven't read. The pop-up and the notification use the same ones, in the same order.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from app.agents import curiosity
from app.clock import utcnow
from app.db.pool import transaction
from app.db.repos import books
from app.db.repos import hooks as repo
from app.domain.sittings import pages_of, sitting_at
from app.errors import AppError, not_found
from app.sarvam import prism
from app.sarvam.gateway import Caller
from app.services import library

log = logging.getLogger("cogni.hooks")

MOST_WRITTEN = 5  # times one place's questions are written again because the reader did something new
LEASE_SECONDS = 60
PARTS_BACK, END_WORDS = 3, 1500  # of what they read, ending where they stopped
SAID_CHARS = 700
_SPARE = "spare:"  # marks a question that only fills in, because none could be written
AGAIN_AFTER = timedelta(hours=12)  # someone who saw a question and came back without reading gets the next one


@dataclass(frozen=True)
class Place:
    """Where a reader stopped, and everything a question about what comes next may be written from."""

    book_id: str
    after_page: int
    title: str
    author: str | None
    read: str  # the end of what they read
    ahead: dict[int, str]  # the next pages by number. Empty for a book of their own: we don't have them
    said: tuple[str, ...]
    slug: str | None = None
    own: str | None = None  # what they said they still wonder
    by_hand: dict[str, Any] | None = None  # for a book that comes with Cogni, in a language its question was written in


async def _place(user: dict[str, Any], book_id: str) -> Place | None:
    uid = user["id"]
    async with transaction() as conn:
        book = await books.get(conn, uid, book_id)
        if book is None:
            raise not_found("book")
        last = await repo.last_reading(conn, uid, book_id)
        if last is None:
            return None
        said = [f"They still wonder: {last['open_question']}"] if last["open_question"] else []
        said += [f"They said about what they read: {last['retelling'][:SAID_CHARS]}"] if last["retelling"] else []
        said += [f"They asked: {q[:300]}" for q in await repo.asked_lumen(conn, uid, book_id, 3)]
        said += [f"They told a friend: {t[:300]}" for t in await repo.told_axo(conn, uid, book_id, 4)]
        stopped = last["last_page"]
        about = (book_id, stopped, book["title"], book["author"])
        if slug := book["library_slug"]:
            n = sitting_at(stopped)
            if n * 2 >= (book["total_pages"] or 0):
                return None  # they finished it
            before = [await library.part(conn, slug, k) for k in range(max(1, n - PARTS_BACK + 1), n + 1)]
            after = await library.part(conn, slug, n + 1)
            by_hand = before[-1].get("question")
            ahead = {pages_of(n + 1)[0] + i: "\n".join(p) for i, p in enumerate(after["pages"])}
            chapter = (before[-1]["place"] or {}).get("chapter")  # it can say who "I" is
            text = " ".join("\n".join(p for part in before for page in part["pages"] for p in page).split()[-END_WORDS:])
            return Place(*about, f"{chapter}\n{text}" if chapter else text, ahead, tuple(said), slug, last["open_question"],
                         {"question": by_hand[user["speak_lang"]], "quote": by_hand["quote"], "page_no": by_hand["page_no"]} if by_hand and user["speak_lang"] in by_hand else None)
        ideas = await repo.checked_ideas(conn, uid, book_id, 8)
    if not ideas and not last["open_question"]:
        return None  # nothing here to be curious about that we wouldn't be making up
    return Place(*about, "\n".join(f"{i['text']} (\"{i['quote']}\")" for i in reversed(ideas)), {}, tuple(said), None, last["open_question"])


def _context(user: dict[str, Any], p: Place) -> str:
    if p.by_hand:
        return hashlib.sha256(json.dumps([p.by_hand, p.own], ensure_ascii=False).encode()).hexdigest()[:32]
    return hashlib.sha256(json.dumps([p.read, sorted(p.ahead.items()), p.said, user["speak_lang"]], ensure_ascii=False).encode()).hexdigest()[:32]


async def prepare(user: dict[str, Any], book_id: str) -> None:
    """Have the questions ready for where this reader stopped. Costs nothing when they are, and never fails anyone who is waiting for something else."""
    stop = await _place(user, book_id)
    if stop is None:
        return
    uid, context, failed = user["id"], _context(user, stop), False
    async with transaction() as conn:
        if not await repo.lease(conn, uid, book_id, stop.after_page, context, LEASE_SECONDS, MOST_WRITTEN):
            return
    own = [{"question": stop.own, "quote": None, "page_no": None}] if stop.own else []
    try:
        picks = [stop.by_hand, *own] if stop.by_hand else await curiosity.write(Caller(uid, user["is_demo"]), stop, user["speak_lang"], lambda names: _met_later(Caller(uid, user["is_demo"]), stop, names), lambda new: _never_read(stop, new)) if stop.read else []
    except AppError as e:
        log.warning("no question written: %s", e.code)
        picks, failed = [], True
    if not picks:  # rather nothing than a question that gives something away. What they wrote themselves can't
        picks, context = own, f"{_SPARE}{context}"[:32]  # so better ones are written next time
    async with transaction() as conn:
        now = await repo.get(conn, uid, book_id, stop.after_page)
        spare_there = now is not None and (now["context"] or "").startswith(_SPARE)
        if now and now["picks"] and context.startswith(_SPARE) and not (own and spare_there):
            await repo.save(conn, uid, book_id, stop.after_page, None, [], count_it=not failed)  # a good one is waiting already: keep it
        else:
            await repo.save(conn, uid, book_id, stop.after_page, context, picks, count_it=not failed)


async def _met_later(caller: Caller, stop: Place, names: set[str]) -> bool:
    """Whether one of these names is first met in pages this reader hasn't read."""
    if not stop.slug:
        return False
    new = await _never_read(stop, names)
    async with transaction() as conn:
        lines = await library.met_later(conn, stop.slug, range(1, sitting_at(stop.after_page) + 1), new)
    return bool(lines) and max((await prism.names_in_story(caller, lines)).values()) >= prism.IN_STORY


async def _never_read(stop: Place, found: set[str]) -> set[str]:
    """Which of these words, or beginnings of words, are nowhere in anything this reader has read of the book."""
    if not stop.slug:
        return set()
    async with transaction() as conn:
        read = (await library.text_up_to(conn, stop.slug, sitting_at(stop.after_page))).lower()
    return {w for w in found if not re.search(rf"\b{re.escape(w.lower())}", read)}


# Asking it


def turn(row: dict[str, Any], now: datetime) -> tuple[int, bool]:
    """(which question, whether to put it in front of them). Each is put in front of a reader once. After that it waits on Home."""
    if row["shown_at"] is None:
        return row["at"], True
    if now - row["shown_at"] > AGAIN_AFTER and row["at"] + 1 < len(row["picks"]):
        return row["at"] + 1, True
    return row["at"], False


async def waiting(conn: repo.Conn, user_id: str, book_id: str, after_page: int) -> dict[str, Any] | None:
    """The question at this place, if it is written. Calls no model."""
    row = await repo.get(conn, user_id, book_id, after_page)
    if row is None or not row["picks"]:
        return None
    at, pop = turn(row, utcnow())
    return {"book_id": book_id, "after_page": after_page, "n": at, "question": row["picks"][at]["question"], "pop": pop, "guess": row["guess"] if at == row["at"] else None}


async def fetch(user: dict[str, Any], book_id: str) -> dict[str, Any] | None:
    """The same, written first if it has to be. If that is happening already, for example because they only just left, wait for it."""
    await prepare(user, book_id)
    for _ in range(LEASE_SECONDS // 2):
        async with transaction() as conn:
            last = await repo.last_reading(conn, user["id"], book_id)
            if last is None:
                return None
            row = await repo.get(conn, user["id"], book_id, last["last_page"])
            if row is None or row["picks"] or not row["writing"]:
                return await waiting(conn, user["id"], book_id, last["last_page"])
        await asyncio.sleep(1)
    return None


async def seen(user: dict[str, Any], book_id: str, after_page: int, n: int, guess: str | None) -> None:
    async with transaction() as conn:
        if not await repo.ask(conn, user["id"], book_id, after_page, n, seen=True):
            raise not_found("question")
        if guess:
            await repo.guess(conn, user["id"], book_id, after_page, guess)


async def for_call(user: dict[str, Any], book_id: str, first: bool) -> dict[str, Any] | None:
    """The question for a notification: the one that waits, or after that one was used, the next. None when there is nothing new to ask."""
    await prepare(user, book_id)
    async with transaction() as conn:
        last = await repo.last_reading(conn, user["id"], book_id)
        row = await repo.get(conn, user["id"], book_id, last["last_page"]) if last else None
        if last is None or row is None:
            return None
        n = row["at"] if first and row["shown_at"] is None else row["at"] + 1
        if n >= len(row["picks"]) or not await repo.ask(conn, user["id"], book_id, last["last_page"], n, seen=False):
            return None
        return dict(row["picks"][n])


async def still_unwritten(user: dict[str, Any], book_id: str) -> bool:
    """Whether a question belongs here but couldn't be written so far, so it is worth trying again another day."""
    async with transaction() as conn:
        last = await repo.last_reading(conn, user["id"], book_id)
        row = await repo.get(conn, user["id"], book_id, last["last_page"]) if last else None
    return row is not None and not row["picks"]


async def answered(conn: repo.Conn, user_id: str, book_id: str, page_from: int, page_to: int) -> dict[str, Any] | None:
    """The question they were asked, now that they have read on: with its line if these pages hold it, whichever part it was asked after.

    Otherwise the one asked just before these pages. `still_open` when we know its answer comes later, so nobody thinks they missed it."""
    asked = [{**r["picks"][r["at"]], "guess": r["guess"], "after_page": r["after_page"]} for r in await repo.asked_before(conn, user_id, book_id, page_from) if r["picks"]]
    found = next((a for a in asked if a["quote"] and page_from <= a["page_no"] <= page_to), None)
    last = next((a for a in asked if a["after_page"] == page_from - 1), None)
    if found:
        return {**{k: found[k] for k in ("question", "quote", "page_no", "guess")}, "still_open": False}
    if last is None or (last["page_no"] and last["page_no"] <= page_to):
        return None  # nothing was asked here, or its answer was read before
    return {"question": last["question"], "quote": None, "page_no": None, "guess": last["guess"], "still_open": last["page_no"] is not None}
