"""Review scheduling (spec 11.4, 11.5). Memory is a pure function of the append-only event log."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Literal

from fsrs import Card, Rating, Scheduler

from app.domain.evidence import AGAIN, HARD

Mode = Literal["fsrs", "ladder"]
LADDER = (1, 5, 14, 30)
IMPORTANCE_WEIGHT = {3: 1.0, 2: 0.6, 1: 0.3}
MAX_SAME_BOOK_RUN = 3

# Fuzzing off: replaying the same events must always give the same dates.
_fsrs = Scheduler(desired_retention=0.90, learning_steps=(), relearning_steps=(), enable_fuzzing=False)


@dataclass(frozen=True)
class Event:
    id: str
    at: datetime
    rating: int | None
    session_id: str | None = None
    previous_event_id: str | None = None


@dataclass(frozen=True)
class Memory:
    card: dict[str, Any]
    ladder_step: int
    due_at: datetime


@dataclass(frozen=True)
class DueIdea:
    idea_id: str
    book_id: str
    importance: int
    card: dict[str, Any]
    due_at: datetime
    lens_weight: float = 1.0


def effective(events: Iterable[Event]) -> list[Event]:
    """Drop corrected events, then keep only the last evidence from each session."""
    ordered = sorted(events, key=lambda e: (e.at, e.id))
    corrected = {e.previous_event_id for e in ordered if e.previous_event_id}
    last: dict[str, Event] = {}
    for e in ordered:
        if e.id not in corrected:
            last[e.session_id or e.id] = e
    return sorted((e for e in last.values() if e.rating is not None), key=lambda e: (e.at, e.id))


def replay(events: Iterable[Event], queued_at: datetime, mode: Mode = "fsrs") -> Memory:
    """Rebuild an idea's memory. With no rated evidence, the first review is the next day."""
    # A fixed card_id: the library's default is the current time, which would break determinism.
    card = Card(card_id=1, due=queued_at + timedelta(days=1))
    step, ladder_due = 0, card.due
    for e in effective(events):
        assert e.rating is not None
        card, _ = _fsrs.review_card(card, Rating(e.rating), review_datetime=e.at)
        if e.rating == AGAIN:
            step = 1
        elif e.rating == HARD:
            step = max(step, 1)
        else:
            step = min(step + 1, len(LADDER))
        ladder_due = e.at + timedelta(days=LADDER[step - 1])
    return Memory(dict(card.to_dict()), step, ladder_due if mode == "ladder" else card.due)


def recall_probability(card: dict[str, Any], now: datetime) -> float:
    return float(_fsrs.get_card_retrievability(Card.from_dict(card), current_datetime=now))  # type: ignore[arg-type]


def due_queue(ideas: Sequence[DueIdea], now: datetime, cap: int) -> list[str]:
    """Highest priority first, never more than three in a row from one book while another waits."""
    due = [i for i in ideas if i.due_at <= now]
    due.sort(key=lambda i: (-IMPORTANCE_WEIGHT[i.importance] * (1 - recall_probability(i.card, now)) * i.lens_weight,
                            i.due_at, i.idea_id))
    chosen: list[DueIdea] = []
    while due and len(chosen) < cap:
        run = chosen[-MAX_SAME_BOOK_RUN:]
        blocked = run[0].book_id if len(run) == MAX_SAME_BOOK_RUN and len({i.book_id for i in run}) == 1 else None
        pick = next((i for i in due if i.book_id != blocked), None)
        if pick is None:
            break  # only the same book is left; the rest stay due for next time
        due.remove(pick)
        chosen.append(pick)
    return [i.idea_id for i in chosen]
