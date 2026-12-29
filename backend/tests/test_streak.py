from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.domain.streak import local_day, replay

IST = ZoneInfo("Asia/Kolkata")
D = date(2026, 12, 1)


def days(*pages):
    return {D + timedelta(days=i): p for i, p in enumerate(pages) if p}


def run(*pages, floor=2):
    return replay(days(*pages), floor, D + timedelta(days=len(pages) - 1))


@pytest.mark.parametrize(("hour", "minute", "expected"), [
    (0, 30, 24), (3, 59, 24), (4, 0, 25), (4, 1, 25), (5, 29, 25), (5, 30, 25), (23, 59, 25)])
def test_ist_day_rolls_over_at_four(hour, minute, expected):
    at = datetime(2026, 12, 25, hour, minute, tzinfo=IST).astimezone(UTC)
    assert local_day(at, "Asia/Kolkata") == date(2026, 12, expected)


def test_utc_date_is_not_the_reading_day():
    # 04:30 IST on the 25th is still the 24th in UTC: the bug in the original diagram.
    at = datetime(2026, 12, 24, 23, 0, tzinfo=UTC)
    assert at.date() == date(2026, 12, 24)
    assert local_day(at, "Asia/Kolkata") == date(2026, 12, 25)


def test_cutoff_is_configurable_and_naive_times_are_refused():
    at = datetime(2026, 12, 25, 0, 30, tzinfo=IST)
    assert local_day(at, "Asia/Kolkata", 0) == date(2026, 12, 25)
    with pytest.raises(ValueError):
        local_day(datetime(2026, 12, 25), "Asia/Kolkata")


def test_empty_and_first_day():
    assert replay({}, 2, D).days == 0
    assert run(5).days == 1


def test_today_unread_does_not_break_the_streak():
    s = run(3, 3, 0)
    assert (s.days, s.floor_met) == (2, False)


def test_below_floor_breaks_without_a_rest_day():
    assert run(3, 1, 3).days == 1
    assert run(*[2] * 5, 0, 2, 0, 2).rested == ()  # the day off that saved the last streak isn't part of this one


def test_five_days_earn_a_rest_day_that_saves_the_streak():
    assert run(*[2] * 5).rest_days == 1
    s = run(*[2] * 5, 0, 2)
    assert (s.days, s.rest_days, s.rested) == (6, 0, (D + timedelta(days=5),))


def test_bank_is_capped_at_two():
    assert run(*[2] * 20).rest_days == 2
    s = run(*[2] * 20, 0, 0, 0, 2)
    assert (s.days, s.rest_days) == (1, 0)


def test_spent_rest_day_does_not_earn():
    # 5 read (bank 1), 1 rest (bank 0), 4 read: only 4 of 5 towards the next one.
    assert run(*[2] * 5, 0, *[2] * 4).rest_days == 0
    assert run(*[2] * 5, 0, *[2] * 5).rest_days == 1


def test_backfill_repairs_a_broken_streak():
    log = days(2, 0, 2)
    today = D + timedelta(days=2)
    assert replay(log, 2, today).days == 1
    log[D + timedelta(days=1)] = 4
    assert replay(log, 2, today).days == 3


def test_future_days_are_ignored():
    assert replay({D: 3, D + timedelta(days=9): 3}, 2, D).days == 1
