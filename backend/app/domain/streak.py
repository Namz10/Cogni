"""Local days, streaks and rest days (spec 11.6). Derived from the log every time, never stored."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

DAYS_PER_REST_DAY = 5
MAX_BANKED = 2


@dataclass(frozen=True)
class Streak:
    days: int
    rest_days: int
    pages_today: int
    floor_met: bool
    rested: tuple[date, ...] = ()  # days off that kept the streak, oldest first


def local_day(instant: datetime, tz: str, cutoff_hours: int = 4) -> date:
    """The reader's day: before the cutoff hour, it is still yesterday."""
    if instant.tzinfo is None:
        raise ValueError("instant must be timezone-aware")
    return (instant.astimezone(ZoneInfo(tz)) - timedelta(hours=cutoff_hours)).date()


def day_start(day: date, tz: str, cutoff_hours: int = 4) -> datetime:
    return datetime.combine(day, time(cutoff_hours), ZoneInfo(tz))


def replay(pages_by_day: Mapping[date, int], floor_pages: int, today: date, floors: Mapping[date, int] | None = None) -> Streak:
    """`floors` holds the minimum each earlier day was read under, so aiming higher never takes away what was earned."""
    floors = {**(floors or {}), today: floor_pages}
    pages_today = pages_by_day.get(today, 0)
    logged = [d for d in pages_by_day if d <= today]
    streak = banked = since_reward = 0
    rested: list[date] = []
    day = min(logged, default=today)
    while day <= today:
        if pages_by_day.get(day, 0) >= floors.get(day, floor_pages):
            streak += 1
            since_reward += 1
            if since_reward == DAYS_PER_REST_DAY:
                banked = min(MAX_BANKED, banked + 1)
                since_reward = 0
        elif day < today:  # today isn't over yet
            if banked > 0:
                banked -= 1  # keeps the streak; a rest day earns nothing itself
                rested.append(day)
            else:
                streak = since_reward = 0
                rested.clear()
        day += timedelta(days=1)
    return Streak(streak, banked, pages_today, pages_today >= floor_pages, tuple(rested))
