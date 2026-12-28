"""Matching what a reader typed to a real book, and deciding whether it is free in India."""

from __future__ import annotations

import re
import unicodedata

from rapidfuzz import fuzz

TITLE_MATCH, AUTHOR_MATCH = 80, 75  # out of 100
PROTECTED_YEARS = 60  # India: a writer's life, then sixty years from the start of the next one
_NOT_WRITERS = re.compile(r"\[(?:Illustrator|Editor|Compiler|Publisher|Photographer|Engraver|Printer|Dubious author|Composer)\]", re.IGNORECASE)
_ANCIENT = re.compile(r"\bB\.?C\.?(?:E\.?)?|century", re.IGNORECASE)
_DATES = re.compile(r",\s*(?:active |approximately |-?\d).*$")
_ROLE = re.compile(r"\s*\[[^\]]*\]")
_ACCENTS = re.compile("[\u0300-\u036f]")  # only these: in Hindi or Tamil the marks are vowels
_POSSESSIVE, _PUNCTUATION, _TZU = re.compile(r"['’]s\b"), re.compile(rf"(?:[^\w\s\u0900-\u0dff]|[_\u0964\u0965])+"), re.compile(r"\s*\btzu\b")
_SMALL = frozenset({"the", "a", "an"})


def plain(text: str) -> str:
    """Lower case, no accents, no punctuation, no articles. "Tzu" and "zi" are two spellings of one Chinese word."""
    text = text.casefold()
    if not text.isascii():  # most titles are, and there are 62,000 of them
        text = _ACCENTS.sub("", unicodedata.normalize("NFKD", text))
    text = _PUNCTUATION.sub(" ", _POSSESSIVE.sub("", text))
    if "tzu" in text:
        text = _TZU.sub("zi", text)
    return " ".join(w for w in text.split() if w not in _SMALL)


def names(people: str) -> str:
    """Names only: "Austen, Jane, 1775-1817" becomes "Jane Austen"."""
    out = []
    for person in people.split(";"):
        name = _DATES.sub("", _ROLE.sub("", person)).strip()
        family, _, given = name.partition(", ")
        given = re.sub(r"\s*\([^)]*\)", "", given.split(",")[0]).strip()
        if name:
            out.append(family if " of " in given else f"{given} {family}".strip())  # "Emperor of Rome" is a title, not a name
    return "; ".join(out)


def last_death(people: str) -> int | None:
    """The year the last writer or translator died, 0 for the ancient world, None if we can't be sure of everyone."""
    years = []
    for person in people.split(";"):
        if not person.strip() or _NOT_WRITERS.search(person):
            continue
        died = re.search(r"-\s*(\d{3,4})\??\s*(?:\[|$)", person.strip())
        if _ANCIENT.search(person):
            years.append(0)
        elif died:
            years.append(int(died[1]))
        else:
            return None
    return max(years, default=None)


def free_in_india(died: int | None, this_year: int) -> bool:
    return died is not None and died + PROTECTED_YEARS < this_year


def title_score(typed: str, title: str) -> float:
    """Both already plain. A few words of a long title count, a little less than the whole of it."""
    whole = fuzz.ratio(typed, title)
    return max(whole, 0.9 * fuzz.token_set_ratio(typed, title)) if " " in typed else whole


def author_score(typed: str, people: str) -> float:
    """Both already plain. Every name typed must be close to one of theirs, so "Paulo Coelho" is never "Ben Jonson"."""
    theirs = people.split()
    if not typed or not theirs:
        return 0.0
    mine = [w for w in typed.split() if len(w) > 1] or typed.split()
    return max(fuzz.ratio(typed, people), sum(max(fuzz.ratio(m, t) for t in theirs) for m in mine) / len(mine))
