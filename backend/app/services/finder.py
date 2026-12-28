"""Finding a free book by its name. The list ships with Cogni, so a search asks no other site."""

from __future__ import annotations

import gzip
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from rapidfuzz import fuzz, process

from app.domain.titles import AUTHOR_MATCH, TITLE_MATCH, author_score, free_in_india, plain, title_score

CATALOGUE = Path(__file__).resolve().parents[1] / "catalogue" / "english.tsv.gz"
SUBTITLE = re.compile(r"[;:]|\s+—\s+|,? or,? ")


@dataclass(frozen=True)
class Found:
    number: int
    title: str
    author: str
    free: bool  # in India
    lens: str  # a story, or something to understand


@lru_cache(maxsize=1)
def _books() -> list[tuple[int, str, str, int | None, str, str, str, list[str]]]:
    out = []
    for line in gzip.decompress(CATALOGUE.read_bytes()).decode().split("\n"):
        number, title, people, died, lens = line.split("\t")
        full, head = plain(title), SUBTITLE.split(title, maxsplit=1)[0]
        out.append((int(number), title, people, int(died) if died else None, "story" if lens else "absorb", full, full if head == title else plain(head),
                    [plain(p) for p in people.split("; ")]))
    return out


@lru_cache(maxsize=1)
def _heads() -> list[str]:
    return [b[6] for b in _books()]


@lru_cache(maxsize=1)
def _fulls() -> list[str]:
    return [b[5] for b in _books()]


def search(title: str, author: str | None, this_year: int, limit: int = 3) -> list[Found]:
    """The closest books, best first. Empty means we know of no copy, free or not."""
    wanted, by = plain(title), plain(author or "")
    if not wanted:
        return []
    hits: dict[tuple[str, str], tuple[float, bool, int, Found]] = {}
    books = _books()
    near = {i for column, score, cutoff in ((_heads(), fuzz.ratio, TITLE_MATCH), (_fulls(), fuzz.ratio, TITLE_MATCH), (_heads(), fuzz.token_set_ratio, TITLE_MATCH / 0.9),
                                            (_fulls(), fuzz.token_set_ratio, TITLE_MATCH / 0.9))
            for _, _, i in process.extract(wanted, column, scorer=score, score_cutoff=cutoff, limit=None)}  # a quick sieve; the rules below decide
    for number, name, people, died, lens, full, head, writers in (books[i] for i in sorted(near)):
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
        found = (score, free, -number, Found(number, name, people, free, lens))
        key = (head, writers[0])
        if key not in hits or found[:3] > hits[key][:3]:  # one line per book, however many editions there are
            hits[key] = found
    return [h[3] for h in sorted(hits.values(), key=lambda h: h[:3], reverse=True)[:limit]]


def by_number(number: int, this_year: int) -> Found | None:
    row = next((b for b in _books() if b[0] == number), None)
    return Found(row[0], row[1], row[2], free_in_india(row[3], this_year), row[4]) if row else None
