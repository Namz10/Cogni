"""Short stretches of the pages someone has read, and the names in them."""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence

from app.domain.text import normalise, words

PASSAGE_WORDS = 120
Passage = tuple[int, str]  # page number, text
_TITLES = re.compile(r"\b(Mr|Mrs|Ms|Dr|St|Prof|Capt|Col|Rev|Messrs)\.")
_CAPITAL = r"[A-Z][a-zà-öø-ÿ]+(?:-[A-Z][a-z]+)?"
_INSIDE = re.compile(rf"(?<![.!?:;\"“”‘'\n—-])(?<![.!?][\"”’'])[ \u00a0][\"“‘'(]?({_CAPITAL})")


def passages(pages: Sequence[Sequence[str]], first_page: int) -> list[Passage]:
    """About PASSAGE_WORDS each, cut at paragraphs, never across a page."""
    out: list[Passage] = []
    for number, page in enumerate(pages, first_page):
        now: list[str] = []
        for paragraph in page:
            now.append(paragraph)
            if sum(len(p.split()) for p in now) >= PASSAGE_WORDS:
                out.append((number, "\n".join(now)))
                now = []
        if now:
            out.append((number, "\n".join(now)))
    return out


def names_in(text: str) -> set[str]:
    """Words with a capital in the middle of a sentence. Only scripts with capitals have any."""
    return set(_INSIDE.findall("\n " + _TITLES.sub(r"\1", text))) - {"Mr", "Mrs", "Ms", "Dr", "Miss", "Sir", "Lady", "Lord"}


def unknown_names(answer: str, known: Iterable[str]) -> set[str]:
    """Words with a capital that are nowhere in what the reader has seen. The first word of a sentence counts too: it can be a name."""
    seen = {w.removesuffix("'s") for text in known for w in words(normalise(text))}
    return {n for n in re.findall(rf"\b{_CAPITAL}", answer) if not set(normalise(n).split("-")) <= seen}
