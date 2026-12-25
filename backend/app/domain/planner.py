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


def plan_today(*, today: date, now: datetime, floor_pages: int, goal_pages: int, review_cap: int,
               books: Sequence[BookView], sessions: Sequence[SessionView], ideas: Sequence[DueIdea]) -> Plan:
    habit = streak.replay(pages_by_day(sessions), floor_pages, today)
    last_read = {s.book_id: s for s in sorted(sessions, key=lambda s: s.created_at)}
    reading = [b for b in books if b.status == "reading"]
    active = max(reading, default=None,
                 key=lambda b: max(b.created_at, last_read[b.id].created_at) if b.id in last_read else b.created_at)
    next_page = None
    if active:
        next_page = last_read[active.id].page_to + 1 if active.id in last_read else 1
        if active.total_pages and next_page > active.total_pages:
            next_page = None
    actions = [s for s in sessions if s.action_line
               and ACTION_AFTER_DAYS <= (today - s.local_day).days <= ACTION_EXPIRES_DAYS]
    actions.sort(key=lambda s: s.created_at, reverse=True)
    return Plan(today, habit, habit.pages_today >= goal_pages, active.id if active else None, next_page,
                due_queue(ideas, now, review_cap), [s.id for s in actions[:MAX_ACTIONS]])
