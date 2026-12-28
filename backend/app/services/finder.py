"""Finding a free book by its name. The list ships with Cogni, so a search asks no other site."""

from __future__ import annotations

import gzip
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.domain.titles import author_score, free_in_india, plain, title_score

CATALOGUE = Path(__file__).resolve().parents[1] / "catalogue" / "english.tsv.gz"
TITLE_MATCH, AUTHOR_MATCH = 80, 75
_SUBTITLE = re.compile(r"[;:]|\s+—\s+|,? or,? ")


@dataclass(frozen=True)
class Found:
    number: int
    title: str
    author: str
    free: bool  # in India


@lru_cache(maxsize=1)
def _books() -> list[tuple[int, str, str, int | None, str, str, list[str]]]:
    out = []
    for line in gzip.decompress(CATALOGUE.read_bytes()).decode().split("\n"):
        number, title, people, died = line.split("\t")
        out.append((int(number), title, people, int(died) if died else None, plain(title), plain(_SUBTITLE.split(title)[0]), [plain(p) for p in people.split("; ")]))
    return out


def search(title: str, author: str | None, this_year: int, limit: int = 3) -> list[Found]:
    """The closest books, best first. Empty means we know of no copy, free or not."""
    wanted, by = plain(title), plain(author or "")
    if not wanted:
        return []
    hits: dict[tuple[str, str], tuple[float, bool, int, Found]] = {}
    for number, name, people, died, full, head, writers in _books():
        score = max(title_score(wanted, head), title_score(wanted, full))
        if score < TITLE_MATCH:
            continue
        if by:
            # The first person named wrote it. Anyone after that may only have translated or adapted it.
            who = max(author_score(by, w) - (15 if i else 0) for i, w in enumerate(writers))
            if who < AUTHOR_MATCH:
                continue
            score += who / 10
        free = free_in_india(died, this_year)
        found = (score, free, -number, Found(number, name, people, free))
        key = (head, writers[0])
        if key not in hits or found[:3] > hits[key][:3]:  # one line per book, however many editions there are
            hits[key] = found
    return [h[3] for h in sorted(hits.values(), key=lambda h: h[:3], reverse=True)[:limit]]
