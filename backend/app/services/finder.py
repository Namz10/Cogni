"""Finding a free book by its name. The lists ship with Cogni, so a search asks no other site: 62,000 books in English, and a few dozen
classics in Indian languages whose whole text ships too."""

from __future__ import annotations

import gzip
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from rapidfuzz import fuzz, process

from app.domain.bookcut import Part
from app.domain.titles import AUTHOR_MATCH, TITLE_MATCH, author_score, free_in_india, plain, title_score

CATALOGUE = Path(__file__).resolve().parents[1] / "catalogue" / "english.tsv.gz"
SURE_IT_IS_THEM = 90  # stricter than for an author typed beside a title: here the name is all there is
INDIAN = CATALOGUE.with_name("indian")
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
        number, title, people, died, lens, full, head, writers = line.split("\t")
        out.append((int(number), title, people, int(died) if died else None, "story" if lens else "absorb", full, head or full, writers.split("; ")))
    return out


def searchable(title: str, people: str) -> tuple[str, str, str]:
    """A title, the title without its subtitle, and the writers, as searches compare them. The catalogue holds them ready, because working them
    out for 62,000 books made the first search after a quiet hour wait for seconds."""
    full, head = plain(title), plain(SUBTITLE.split(title, maxsplit=1)[0])
    return full, "" if head == full else head, "; ".join(plain(p) for p in people.split("; "))


@lru_cache(maxsize=1)
def _writers() -> list[str]:
    return sorted({b[7][0] for b in _books() if b[7]})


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


def by_author(name: str, this_year: int, limit: int = 9) -> list[Found]:
    """Someone typed a writer's name where a title goes. Their free books, the ones that joined the catalogue first in front: those are the ones people know."""
    wanted = plain(name)
    if len(wanted.split()) < 2:
        return []
    hits: dict[str, Found] = {}
    near = {name for name, _, _ in process.extract(wanted, _writers(), scorer=fuzz.token_set_ratio, score_cutoff=80, limit=None)}  # a quick sieve
    them = {name for name in near if author_score(wanted, name) >= SURE_IT_IS_THEM}
    for number, title, people, died, lens, _, head, writers in sorted((b for b in _books() if b[7] and b[7][0] in them), key=lambda b: b[0]) if them else ():
        about_them = any(w in head.split() for w in wanted.split() if len(w) > 3) or re.search(r"\b(?:works|index|letters|complete|quotes|quotations)\b", head)
        if free_in_india(died, this_year) and not about_them:
            hits.setdefault(head, Found(number, title, people, True, lens))
    return list(hits.values())[:limit]


def classics_by(name: str) -> list[dict[str, Any]]:
    wanted = plain(name)
    return [c for c in classics() if any(plain(a) == wanted for a in (c["author"], *c["author_also"]))][:6]


def by_number(number: int, this_year: int) -> Found | None:
    row = next((b for b in _books() if b[0] == number), None)
    return Found(row[0], row[1], row[2], free_in_india(row[3], this_year), row[4]) if row else None


@lru_cache(maxsize=1)
def classics() -> list[dict[str, Any]]:
    """Classics in Indian languages: slug, lang, title, author, and how people write both in English letters."""
    return json.loads((INDIAN / "index.json").read_text(encoding="utf-8"))


def search_classics(title: str, author: str | None, limit: int = 3) -> list[dict[str, Any]]:
    wanted, by = plain(title), plain(author or "")
    scored = [(max(title_score(wanted, plain(t)) for t in (c["title"], *c["title_also"])), c) for c in classics()
              if not by or max(author_score(by, plain(a)) for a in (c["author"], *c["author_also"])) >= AUTHOR_MATCH]
    return [c for score, c in sorted(scored, key=lambda s: -s[0]) if score >= TITLE_MATCH][:limit]


def open_classic(slug: str) -> tuple[dict[str, Any], list[Part]] | None:
    if all(c["slug"] != slug for c in classics()):  # what a reader sends never becomes a path
        return None
    book = json.loads(gzip.decompress((INDIAN / f"{slug}.json.gz").read_bytes()))
    parts = [Part(p["chapter"], p["chapter_part"], p["chapter_parts"], tuple(tuple(page) for page in p["pages"])) for p in book["parts"]]  # type: ignore[arg-type]
    return {k: book[k] for k in ("slug", "title", "author", "lang", "lens", "source_url")}, parts
