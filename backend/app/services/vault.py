"""Reviews, the Vault, export and leaving."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from app.clock import utcnow
from app.db.pool import transaction
from app.db.repos import books, memory
from app.db.repos import vault as repo
from app.domain import evidence, review
from app.domain.scheduler import DueIdea, due_queue
from app.domain.streak import day_start, local_day
from app.errors import AppError, not_found
from app.sarvam import prism
from app.sarvam.gateway import Caller
from app.services import uploads
from app.services.auth import new_id

log = logging.getLogger("cogni.vault")


SAYS = {"forgot": "could_not_answer", "partly": "partial", "kept": "recalled"}  # the reader's own rating, as a verdict


def _day(user: dict[str, Any]) -> tuple[str, int]:
    return user["tz"], user["day_cutoff_hours"]


async def due(user: dict[str, Any]) -> list[dict[str, Any]]:
    now = utcnow()
    async with transaction() as conn:
        waiting = await memory.due(conn, user["id"], now)
        asked = await memory.answered_since(conn, user["id"], day_start(local_day(now, *_day(user)), *_day(user)))
        ideas = {i["id"]: i for i in await repo.ideas(conn, user["id"])}
    order = due_queue([DueIdea(i["idea_id"], i["book_id"], i["importance"], i["card_json"], i["due_at"]) for i in waiting if i["idea_id"] in ideas],
                      now, max(0, user["review_cap"] - asked))
    out = []
    for i in (ideas[n] for n in order):
        form, question = review.question(i["cue"], i["reviews"])
        out.append({"idea_id": i["id"], "book_id": i["book_id"], "book_title": i["book_title"], "origin": i["origin"], "form": form, "question": question})
    return out


async def answer(user: dict[str, Any], idea_id: str, key: str | None, text: str | None, self_rating: str | None) -> dict[str, Any]:
    """Grade a spoken or typed answer, or record the reader's own rating. Own words are only ever self-rated."""
    uid, now = user["id"], utcnow()
    key = f"review:{uid}:{key or new_id()}"
    async with transaction() as conn:
        idea = await repo.idea(conn, uid, idea_id)
        if idea is None:
            raise not_found("idea")
        if (seen := await repo.event_by_key(conn, uid, key)) and seen["idea_id"] == idea_id:
            if not (self_rating and seen["model"]):
                return _reveal(idea, seen["verdict"], False)
            # Tembo judged this answer and the reader says otherwise. They have the last word here too.
            label, mine = SAYS[self_rating], f"{key}:mine"
            if await repo.event_by_key(conn, uid, mine) is None:
                await memory.add_event(conn, idea_id, label, review.SELF_RATINGS[self_rating], mine, at=now, previous=seen["id"], note="self-rated")
                await memory.rebuild(conn, uid, user["scheduler"], [idea_id])
            fresh = await repo.idea(conn, uid, idea_id)
            assert fresh is not None
            return _reveal(fresh, label, False)
    _still_due(idea, now)
    probabilities, threshold, model = None, None, None
    if self_rating:
        label, rating = SAYS[self_rating], review.SELF_RATINGS[self_rating]
    elif idea["origin"] == "own_words" or not text:
        return _reveal(idea, None, True)
    else:
        caller = Caller(uid, user["is_demo"])
        try:
            probabilities = (await prism.judge_ideas(caller, book_title=idea["book_title"], lens="review", retelling=text, ideas=[idea]))[idea_id]
            found = evidence.judge(probabilities)
            label, threshold, model = review.label_for_review(found.label), found.threshold, prism.MODEL
            gap = (now - (idea["last_seen_at"] or idea["created_at"])).total_seconds() / 86400
            reasoned = label == "recalled" and gap >= evidence.EASY_GAP_DAYS and await prism.reason_or_example_noul(caller, text, idea["text"]) >= evidence.TAU["recalled"]
        except AppError as e:
            log.warning("review grading failed: %s", e.code)
            return _reveal(idea, None, True)
        if label == "unsure":
            return _reveal(idea, "unsure", True)
        rated = evidence.rating(label, gap_days=gap, reasoned=reasoned)
        assert rated is not None
        rating = rated
    async with transaction() as conn:
        await repo.idea(conn, uid, idea_id)  # locks it, so two answers can't both count
        if await repo.event_by_key(conn, uid, key) is None:
            _still_due(await repo.idea(conn, uid, idea_id), now)  # read again: what came with the lock may be from before the other answer
            await memory.add_event(conn, idea_id, label, rating, key, at=now, probabilities=probabilities, threshold=threshold, model=model,
                                   note="self-rated" if self_rating else None)
            await memory.rebuild(conn, uid, user["scheduler"], [idea_id])
        fresh = await repo.idea(conn, uid, idea_id)
        assert fresh is not None
    return _reveal(fresh, label, False)


def _still_due(idea: dict[str, Any] | None, now: datetime) -> None:
    if idea is None or not idea["in_queue"] or idea["due_at"] is None or idea["due_at"] > now:
        raise AppError(409, "not_due", "This one isn't due yet.")


def _reveal(idea: dict[str, Any], label: str | None, rate_yourself: bool) -> dict[str, Any]:
    return {"label": label, "needs_self_rating": rate_yourself, "next_due_at": None if rate_yourself else idea["due_at"],
            **{k: idea[k] for k in ("text", "text_local", "quote", "page_no", "origin", "book_title")}}


async def change(user: dict[str, Any], idea_id: str, sent: dict[str, Any]) -> dict[str, Any]:
    uid = user["id"]
    async with transaction() as conn:
        idea = await repo.idea(conn, uid, idea_id)
    if idea is None:
        raise not_found("idea")
    changes = dict(sent)
    if "text" in sent and sent["text"] != idea["text"]:
        changes["text_local"] = None
        # An idea from the page keeps its promise: whatever it says, the quote must support it.
        if idea["origin"] == "page" and await prism.quote_support_noul(Caller(uid, user["is_demo"]), idea["quote"], sent["text"]) < evidence.QUOTE_SUPPORT:
            raise AppError(422, "quote_does_not_support", "The line from the book has to back this up, and here it doesn't quite. Say what the line says, in your words.")
    async with transaction() as conn:
        await repo.change(conn, uid, idea_id, changes)
        await memory.rebuild(conn, uid, user["scheduler"], [idea_id])
        fresh = await repo.idea(conn, uid, idea_id)
    if fresh is None:
        raise not_found("idea")
    return fresh


async def remove(user: dict[str, Any], idea_id: str) -> None:
    async with transaction() as conn:
        if not await repo.delete(conn, user["id"], idea_id):
            raise not_found("idea")


async def export(user: dict[str, Any]) -> str:
    """One Markdown file. JSON strings are valid YAML, so a title can't break the front matter."""
    async with transaction() as conn:
        sessions = await repo.sealed_sessions(conn, user["id"])
        ideas = await repo.ideas(conn, user["id"])
    titles = {r["book_id"]: r["book_title"] for r in (*sessions, *ideas)}
    lines = ["---", 'title: "Cogni export"', f"exported: {utcnow().date()}", f"books: {json.dumps(sorted(set(titles.values())), ensure_ascii=False)}",
             f"ideas: {len(ideas)}", "tags: [reading, cogni]", "---", ""]
    for book_id in sorted(titles, key=lambda b: (titles[b], b)):
        rows = [s for s in sessions if s["book_id"] == book_id]
        lines += [f"# {_line(titles[book_id])}", *([f"by {_line(rows[0]['author'])}"] if rows and rows[0]["author"] else []), ""]
        for s in rows:
            lines += [f"## Pages {s['page_from']} to {s['page_to']}, {s['local_day']}", "", *([_line(s["takeaway"]), ""] if s["takeaway"] else [])]
            lines += [f"You said: {_line(s['retelling'])}", ""] if s["retelling"] else []
            lines += [f"- [{'x' if s['action_done'] else ' '}] {_line(s['action_line'])}", ""] if s["action_line"] else []
            lines += [f"Still wondering: {_line(s['open_question'])}", ""] if s["open_question"] else []
        kept = sorted((i for i in ideas if i["book_id"] == book_id), key=lambda i: i["page_no"] or 0)  # in the order of the book
        lines += ["## Ideas", ""] if kept else []
        for i in kept:
            lines += [f"- {_line(i['text'])}", f"  > {_line(i['quote'])} (p. {i['page_no']})" if i["quote"] else "  (in your own words)"]
        lines += [""] if kept else []
    return "\n".join(lines)


def _line(s: str) -> str:
    return " ".join(s.split())


async def delete_account(user: dict[str, Any]) -> None:
    await _discard_photos(user, None)
    async with transaction() as conn:
        await repo.delete_user(conn, user["id"])


async def remove_book(user: dict[str, Any], book_id: str) -> None:
    """The book, and everything the reader did with it. Talks about it stay: they belong to Axo."""
    await _discard_photos(user, book_id)
    async with transaction() as conn:
        if not await books.remove(conn, user["id"], book_id):
            raise not_found("book")


async def _discard_photos(user: dict[str, Any], book_id: str | None) -> None:
    async with transaction() as conn:
        paths = await repo.stored_files(conn, user["id"], book_id)
    for path in paths:
        try:
            await uploads.discard(path)
        except Exception as e:  # noqa: BLE001 - without the row, nothing would ever delete this file
            log.warning("blob delete failed: %s", type(e).__name__)
            raise AppError(503, "storage_unavailable", "Couldn't delete your page photos yet. Try again in a minute.", True) from None
