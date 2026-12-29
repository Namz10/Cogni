"""Logging pages and building Today. Never calls Sarvam, so the habit survives any AI outage."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, timedelta
from typing import Any

from psycopg import AsyncConnection

from app.clock import utcnow
from app.db.repos import books, memory, reading, users
from app.domain import streak
from app.domain.pages import count_pages
from app.domain.planner import BookView, SessionView, floors, pages_by_day, plan_today
from app.domain.scheduler import DueIdea
from app.errors import AppError, not_found
from app.services.auth import new_id

HEAT_DAYS = 84


def streak_out(s: streak.Streak, goal_pages: int) -> dict[str, Any]:
    return {"days": s.days, "rest_days": s.rest_days, "pages_today": s.pages_today, "floor_met": s.floor_met,
            "goal_met": s.pages_today >= goal_pages, "rested": s.rested[-7:]}


def _views(rows: Sequence[dict[str, Any]]) -> list[SessionView]:
    return [SessionView(r["id"], r["book_id"], r["local_day"], r["created_at"], r["pages_counted"], r["action_line"], r["floor_pages"]) for r in rows]


async def log_pages(conn: AsyncConnection[dict[str, Any]], user: dict[str, Any], request_id: str | None, book_id: str,
                    page_from: int, page_to: int, lens: str | None, hunt_question: str | None) -> tuple[dict[str, Any], bool]:
    """Returns (session, created). Repeating a request id returns the first result."""
    await users.lock(conn, user["id"])  # one log at a time per reader, so overlaps are counted correctly
    today = streak.local_day(utcnow(), user["tz"], user["day_cutoff_hours"])
    session = await reading.by_request_id(conn, user["id"], request_id) if request_id else None
    created = session is None
    if session is None:
        book = await books.get(conn, user["id"], book_id)
        if book is None:
            raise not_found("book")
        if book["total_pages"] and page_to > book["total_pages"]:
            raise AppError(422, "page_beyond_book", f"This book has {book['total_pages']} pages.")
        lens = lens or book["lens"]
        question = (hunt_question or book["hunt_question"]) if lens == "hunt" else None
        if lens == "hunt" and not question:
            raise AppError(422, "hunt_question_required", "What question are you reading for?")
        logged = await reading.ranges(conn, user["id"], book_id)
        count = count_pages((page_from, page_to),
                            [(r["page_from"], r["page_to"]) for r in logged if r["local_day"] == today],
                            [(r["page_from"], r["page_to"]) for r in logged if r["local_day"] < today])
        session = await reading.create(conn, user["id"], {
            "id": new_id(), "book_id": book_id, "client_request_id": request_id, "page_from": page_from, "page_to": page_to,
            "pages_counted": count.pages_counted, "is_reread": count.is_reread, "lens": lens, "hunt_question": question,
            "local_day": today, "state": "logged", "checking": False, "floor_pages": user["floor_pages"]})
        last = book["last_page"] or 0
        over = last > 0 and (book["status"] == "finished" or (book["total_pages"] or last + 1) <= last)
        if again := over and page_from <= max(1, 0 if book["library_slug"] else last // 10):  # from the start: a second reading
            await books.begin_again(conn, user["id"], book_id, session["id"])
        if book["status"] != "reading" and (again or not over or page_from > last):  # a favourite part once more leaves it finished
            await books.update(conn, user["id"], book_id, {"status": "reading"})
    history = _views(await reading.history(conn, user["id"]))
    session["streak"] = streak_out(streak.replay(pages_by_day(history), user["floor_pages"], today, floors(history)), user["goal_pages"])
    return session, created


async def today(conn: AsyncConnection[dict[str, Any]], user: dict[str, Any]) -> dict[str, Any]:
    now = utcnow()
    day: date = streak.local_day(now, user["tz"], user["day_cutoff_hours"])
    shelf = {b["id"]: b for b in await books.list_all(conn, user["id"])}
    history = {s.id: s for s in _views(await reading.history(conn, user["id"]))}
    due = {i["idea_id"]: i for i in await memory.due(conn, user["id"], now)}
    asked = await memory.answered_since(conn, user["id"], streak.day_start(day, user["tz"], user["day_cutoff_hours"]))
    plan = plan_today(
        today=day, now=now, floor_pages=user["floor_pages"], goal_pages=user["goal_pages"], review_cap=max(0, user["review_cap"] - asked),
        books=[BookView(b["id"], b["status"], b["created_at"], b["total_pages"], b["last_page"]) for b in shelf.values()],
        sessions=list(history.values()),
        ideas=[DueIdea(i["idea_id"], i["book_id"], i["importance"], i["card_json"], i["due_at"]) for i in due.values()])
    pages = pages_by_day(list(history.values()))
    return {
        "local_day": day,
        "streak": streak_out(plan.streak, user["goal_pages"]),
        "floor_pages": user["floor_pages"],
        "goal_pages": user["goal_pages"],
        "active_book": shelf[plan.active_book_id] if plan.active_book_id else None,
        "next_page": plan.next_page,
        "due_ideas": [{"id": i, "book_id": due[i]["book_id"], "cue": due[i]["cue"], "book_title": due[i]["book_title"]} for i in plan.due_idea_ids],
        "due_actions": [{"session_id": i, "book_id": history[i].book_id, "action_line": history[i].action_line,
                         "local_day": history[i].local_day} for i in plan.due_action_session_ids],
        "heat": [{"day": d, "pages": pages.get(d, 0)} for d in (day - timedelta(days=n) for n in range(HEAT_DAYS - 1, -1, -1))],
        "open_session": await reading.latest_open(conn, user["id"], day),
        "unchecked": await reading.last_unchecked(conn, user["id"]),
    }
