"""Short stretches of the pages someone has read, and the names in them."""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Sequence

from app.domain.text import normalise, words

PASSAGE_WORDS = 120
Passage = tuple[int, str]  # page number, text
_TITLES = re.compile(r"\b(Mr|Mrs|Ms|Dr|St|Prof|Capt|Col|Rev|Messrs)\.")
_SENTENCE = re.compile(r"(?<=[.!?”\"])\s+|\n")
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


def about(text: str, pages: Sequence[Passage], most_words: int) -> list[Passage]:
    """Passages that together have the most telling words of this text, in reading order. A word is telling when few passages have it, and counts for less
    once a chosen passage has it: an answer may draw on six pages, and six passages that say the same thing would show one of them."""
    bags = [set(words(normalise(t))) for _, t in pages]
    whole = {w: math.log(1 + len(pages) / n) for w in set(words(normalise(text))) if len(w) > 2 and (n := sum(w in b for b in bags))}
    left, chosen, size = dict(whole), [], 0
    rest = set(range(len(pages)))
    while rest and size < most_words:
        i = max(rest, key=lambda i: (sum(v for w, v in left.items() if w in bags[i]), sum(v for w, v in whole.items() if w in bags[i]), i))
        rest.remove(i)
        chosen.append(i)
        size += len(pages[i][1].split())
        left = {w: v * 0.3 if w in bags[i] else v for w, v in left.items()}
    return [pages[i] for i in sorted(chosen)]


def lines_with(word: str, text: str, most: int = 3) -> list[str]:
    """The first few sentences with this word. Those that start with it come last: there a capital says nothing about it."""
    found = [(m.start(), s) for s in map(str.strip, _SENTENCE.split(_TITLES.sub(r"\1", text))) if (m := re.search(rf"\b{re.escape(word)}\b", s))]
    found.sort(key=lambda hit: not re.search(r"\w", hit[1][:hit[0]]))
    return [s[max(0, at - 120):at + 120] for at, s in found[:most]]


def names_in(text: str) -> set[str]:
    """Words with a capital in the middle of a sentence. Only scripts with capitals have any."""
    return set(_INSIDE.findall("\n " + _TITLES.sub(r"\1", text))) - {"Mr", "Mrs", "Ms", "Dr", "Miss", "Sir", "Lady", "Lord"}


def unknown_names(answer: str, known: Iterable[str]) -> set[str]:
    """Words with a capital that are nowhere in what the reader has seen. The first word of a sentence counts too: it can be a name."""
    seen = {w.removesuffix("'s") for text in known for w in words(normalise(text))}
    seen |= {w[:-1] for w in seen if w.endswith("s")} | {f"{w}s" for w in seen}  # "a Swede" is no stranger after "them Swedes"
    return {n for n in re.findall(rf"\b{_CAPITAL}", answer) if not set(normalise(n).split("-")) <= seen}
