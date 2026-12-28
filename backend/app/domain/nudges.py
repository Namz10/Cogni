"""When to call a reader back. Three times at most for one place in a book, never at night, and never once they are back."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

FIRST = timedelta(hours=1)
LATER_DAYS = (1, 3)  # after the first: the next day, and once more two days after that. Then silence
QUIET_FROM, QUIET_TO = time(22), time(8)
KEEP = timedelta(hours=4)  # a phone that is off for longer than this doesn't need the message any more
FORGOTTEN = timedelta(days=7)  # nobody is called back to something they left this long ago


def usual_time(read_at: Sequence[datetime], tz: str) -> time:
    """The time of day this reader mostly reads at, going by the last ten times."""
    minutes = sorted(t.hour * 60 + t.minute for t in (r.astimezone(ZoneInfo(tz)) for r in read_at[-10:]))
    return time(*divmod(minutes[(len(minutes) - 1) // 2], 60))


def awake(at: datetime, tz: str) -> datetime:
    """The same moment, or the end of the night if it falls in one."""
    local = at.astimezone(ZoneInfo(tz))
    if QUIET_TO <= local.time() < QUIET_FROM:
        return at
    morning = local.date() + timedelta(days=local.time() >= QUIET_FROM)
    return datetime.combine(morning, QUIET_TO, ZoneInfo(tz)).astimezone(at.tzinfo)


def lifetime(sent_at: datetime, tz: str) -> int:
    """Seconds a push service may hold a call for a phone that is off: a few hours, and never into the night."""
    local = sent_at.astimezone(ZoneInfo(tz))
    night = datetime.combine(local.date(), QUIET_FROM, ZoneInfo(tz)).astimezone(sent_at.tzinfo)
    return max(0, int(min(KEEP, night - sent_at).total_seconds()))


def next_call(sent: int, now: datetime, read_at: Sequence[datetime], tz: str) -> datetime | None:
    """`read_at` holds when each part was finished, oldest first. The last one is the place they stopped at."""
    stopped = read_at[-1]
    if sent == 0:
        return None if now - stopped > FORGOTTEN else awake(now + FIRST, tz)
    if sent > len(LATER_DAYS):
        return None
    zone = ZoneInfo(tz)
    day = stopped.astimezone(zone).date() + timedelta(days=LATER_DAYS[sent - 1])
    while (at := awake(datetime.combine(day, usual_time(read_at, tz), zone).astimezone(now.tzinfo), tz)) < now + FIRST:
        day += timedelta(days=1)
    return at if at - stopped < FORGOTTEN else None
