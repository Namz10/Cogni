"""Takeaway check (spec 11.7). Different-script quotes need the caller to ask Prism about translation."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from rapidfuzz import fuzz

from app.domain.text import normalise, script, words

MIN_WORDS = 6
COPY_SCORE = 85.0
TRANSLATION_COPY = 0.85

TOO_SHORT = "Say it in at least six words, so tomorrow's you can follow it."
COPIED = "That is the book's sentence. How would you say it?"


@dataclass(frozen=True)
class SealCheck:
    ok: bool
    code: str | None = None
    message: str | None = None
    cross_script_quotes: list[str] = field(default_factory=list)


def check_takeaway(takeaway: str, quotes: Sequence[str]) -> SealCheck:
    text = normalise(takeaway)
    if len(words(text)) < MIN_WORDS:
        return SealCheck(False, "takeaway_too_short", TOO_SHORT)
    own_script = script(text)
    same = [q for q in quotes if script(q) == own_script]
    if any(fuzz.token_set_ratio(text, normalise(q)) >= COPY_SCORE for q in same):
        return SealCheck(False, "takeaway_copied", COPIED)
    return SealCheck(True, cross_script_quotes=[q for q in quotes if script(q) != own_script])
