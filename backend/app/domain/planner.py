"""Today's plan (spec 9.5). Plain rules, no model calls."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime

from app.domain import streak
from app.domain.scheduler import DueIdea, due_queue

ACTION_AFTER_DAYS = 5
ACTION_EXPIRES_DAYS = 14  # stop asking after two weeks: no nagging
MAX_ACTIONS = 3


@dataclass(frozen=True)
class BookView:
    id: str
    status: str
    created_at: datetime
    total_pages: int | None


@dataclass(frozen=True)
class SessionView:
    id: str
    book_id: str
    local_day: date
    created_at: datetime
    page_to: int
    pages_counted: int
    action_line: str | None = None
    floor_pages: int | None = None  # the minimum that held on that day


@dataclass(frozen=True)
class Plan:
    local_day: date
    streak: streak.Streak
    goal_met: bool
    active_book_id: str | None
    next_page: int | None
    due_idea_ids: list[str]
    due_action_session_ids: list[str]


def pages_by_day(sessions: Sequence[SessionView]) -> dict[date, int]:
    totals: dict[date, int] = {}
    for s in sessions:
        totals[s.local_day] = totals.get(s.local_day, 0) + s.pages_counted
    return totals


def place(latest: int, furthest: int, total: int | None) -> int:
    """The page a reader stopped at: the furthest one, however often they go back. Once they have been to the end, the latest: they are reading it again."""
    return latest if total and furthest >= total else furthest


def floors(sessions: Sequence[SessionView]) -> dict[date, int]:
    out: dict[date, int] = {}
    for s in sessions:
        if s.floor_pages:
            out[s.local_day] = min(s.floor_pages, out.get(s.local_day, s.floor_pages))
    return out


def plan_today(*, today: date, now: datetime, floor_pages: int, goal_pages: int, review_cap: int,
               books: Sequence[BookView], sessions: Sequence[SessionView], ideas: Sequence[DueIdea]) -> Plan:
    habit = streak.replay(pages_by_day(sessions), floor_pages, today, floors(sessions))
    last_read = {s.book_id: s for s in sorted(sessions, key=lambda s: s.created_at)}
    furthest: dict[str, int] = {}
    for s in sessions:
        furthest[s.book_id] = max(s.page_to, furthest.get(s.book_id, 0))
    # A book that was just read to its end stays until another is begun, so there is something to celebrate.
    reading = [b for b in books if b.status == "reading"] or [
        b for b in books if b.status == "finished" and b.total_pages and b.id in last_read and last_read[b.id].page_to >= b.total_pages]
    active = max(reading, default=None,
                 key=lambda b: max(b.created_at, last_read[b.id].created_at) if b.id in last_read else b.created_at)
    next_page = None
    if active:
        next_page = place(last_read[active.id].page_to, furthest[active.id], active.total_pages) + 1 if active.id in last_read else 1
        if active.total_pages and next_page > active.total_pages:
            next_page = None
    actions = [s for s in sessions if s.action_line
               and ACTION_AFTER_DAYS <= (today - s.local_day).days <= ACTION_EXPIRES_DAYS]
    actions.sort(key=lambda s: s.created_at, reverse=True)
    return Plan(today, habit, habit.pages_today >= goal_pages, active.id if active else None, next_page,
                due_queue(ideas, now, review_cap), [s.id for s in actions[:MAX_ACTIONS]])
