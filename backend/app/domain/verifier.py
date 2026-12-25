"""Span verifier (N4, spec 11.1): a quote must really be on the page, unaltered.

This is the deterministic half. The caller then asks Prism whether the quote supports the claim.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

from rapidfuzz import fuzz

from app.domain.text import fold, tidy, words

MIN_WORDS, MAX_WORDS, MIN_SCORE = 5, 25, 92.0

NEGATIONS = frozenset(
    "no not never none neither nor without hardly cannot "
    "नहीं ना न मत बिना".split()
)
_NEGATIONS = frozenset(unicodedata.normalize("NFKC", w) for w in NEGATIONS)
_NUMBER_WORDS = {w: str(i) for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())} | {"hundred": "100", "thousand": "1000"}


@dataclass(frozen=True)
class SpanResult:
    ok: bool
    score: float = 0.0
    matched: str | None = None  # the page's own wording, for storage
    reason: str | None = None


def numbers(s: str) -> Counter[str]:
    """Digits in any script (4 and ४ are equal) and small English number words."""
    found = ["".join(str(unicodedata.digit(c)) for c in run) for run in re.findall(r"\d+", s)]
    return Counter(found + [_NUMBER_WORDS[w] for w in words(s) if w in _NUMBER_WORDS])


def negations(s: str) -> int:
    return sum(w in _NEGATIONS or w.endswith("n't") for w in words(s))


def _is_word_char(c: str) -> bool:
    return bool(words(c)) or unicodedata.category(c).startswith("M")


def _snap(text: str, start: int, end: int) -> tuple[int, int]:
    """Widen a span so it never starts or ends inside a word."""
    while 0 < start < len(text) and _is_word_char(text[start - 1]) and _is_word_char(text[start]):
        start -= 1
    while 0 < end < len(text) and _is_word_char(text[end - 1]) and _is_word_char(text[end]):
        end += 1
    return start, end


def verify_quote(quote: str, page_text: str) -> SpanResult:
    q = fold(tidy(quote)).strip(" \"'.,;:-…")
    page = tidy(page_text)
    p = fold(page)
    if not MIN_WORDS <= (n := len(words(q))) <= MAX_WORDS:
        return SpanResult(False, reason=f"the quote has {n} words; use {MIN_WORDS} to {MAX_WORDS} words in a row")
    start = p.find(q)
    if start >= 0:
        start, end = _snap(p, start, start + len(q))
        if end - start == len(q):
            return SpanResult(True, 100.0, page[start:end])
    alignment = fuzz.partial_ratio_alignment(q, p, score_cutoff=MIN_SCORE)
    if alignment is None or len(p) < len(q):
        return SpanResult(False, reason="quote not found on page")
    start, end = _snap(p, alignment.dest_start, alignment.dest_end)
    span = p[start:end].strip()
    score = fuzz.ratio(q, span)
    if score < MIN_SCORE:
        return SpanResult(False, score, reason="quote not found on page")
    if numbers(q) != numbers(span):
        return SpanResult(False, score, reason="a number in the quote differs from the page")
    if negations(q) != negations(span):
        return SpanResult(False, score, reason="a negation in the quote differs from the page")
    return SpanResult(True, score, page[start:end].strip())
