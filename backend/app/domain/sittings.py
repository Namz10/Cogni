"""Library books are read in sittings. One sitting is two pages, so finishing one keeps the day at the default minimum."""

from __future__ import annotations

PAGES_PER_SITTING = 2


def pages_of(sitting: int) -> tuple[int, int]:
    """First and last page of a sitting, counted from 1."""
    last = sitting * PAGES_PER_SITTING
    return last - PAGES_PER_SITTING + 1, last


def sitting_at(page: int) -> int:
    return (page + PAGES_PER_SITTING - 1) // PAGES_PER_SITTING
