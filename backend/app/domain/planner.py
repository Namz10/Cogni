"""Today's plan (spec 9.5). Plain rules, no model calls."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime

from app.domain import streak
from app.domain.nudges import FORGOTTEN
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
    last_page: int | None = None  # how far this reading of it has got


@dataclass(frozen=True)
class SessionView:
    id: str
    book_id: str
    local_day: date
    created_at: datetime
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


def floors(sessions: Sequence[SessionView]) -> dict[date, int]:
    out: dict[date, int] = {}
    for s in sessions:
        if s.floor_pages:
            out[s.local_day] = min(s.floor_pages, out.get(s.local_day, s.floor_pages))
    return out


def plan_today(*, today: date, now: datetime, floor_pages: int, goal_pages: int, review_cap: int,
               books: Sequence[BookView], sessions: Sequence[SessionView], ideas: Sequence[DueIdea]) -> Plan:
    habit = streak.replay(pages_by_day(sessions), floor_pages, today, floors(sessions))
    last_read = {s.book_id: s.created_at for s in sorted(sessions, key=lambda s: s.created_at)}
    # A book that was just read to its end stays until another is begun, so there is something to celebrate.
    reading = [b for b in books if b.status == "reading"] or [
        b for b in books if b.status == "finished" and b.total_pages and (b.last_page or 0) >= b.total_pages]

    def in_hand(b: BookView) -> tuple[bool, datetime]:
        """The book read last leads for as long as the phone may ask about it, so Home and the phone always speak of the same one. After that, the newest."""
        read = last_read.get(b.id)
        return read is not None and now - read <= FORGOTTEN, max(b.created_at, read) if read else b.created_at
    active = max(reading, default=None, key=in_hand)
    next_page = None
    if active:
        next_page = (active.last_page or 0) + 1
        if active.total_pages and next_page > active.total_pages:
            next_page = None
    actions = [s for s in sessions if s.action_line
               and ACTION_AFTER_DAYS <= (today - s.local_day).days <= ACTION_EXPIRES_DAYS]
    actions.sort(key=lambda s: s.created_at, reverse=True)
    return Plan(today, habit, habit.pages_today >= goal_pages, active.id if active else None, next_page,
                due_queue(ideas, now, review_cap), [s.id for s in actions[:MAX_ACTIONS]])
