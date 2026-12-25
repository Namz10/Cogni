"""Page accounting (spec 11.8)."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

Range = tuple[int, int]  # inclusive


@dataclass(frozen=True)
class PageCount:
    pages_counted: int
    is_reread: bool


def merge(ranges: Iterable[Range]) -> list[Range]:
    merged: list[Range] = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def size(ranges: Iterable[Range]) -> int:
    return sum(end - start + 1 for start, end in merge(ranges))


def count_pages(new: Range, same_day: Iterable[Range], earlier: Iterable[Range]) -> PageCount:
    """Count only pages not already logged for this book today.

    A re-read is a range wholly covered by earlier days. It still counts towards the habit.
    """
    today = list(same_day)
    before = list(earlier)
    counted = size([*today, new]) - size(today)
    return PageCount(counted, bool(before) and size([*before, new]) == size(before))


def idea_caps(snapped_pages: int) -> tuple[int, int]:
    """(max ideas, max core ideas), scaled by pages photographed, never by pages logged."""
    if snapped_pages <= 0:
        return 0, 0
    return min(12, max(3, snapped_pages * 3)), min(5, snapped_pages * 2)
