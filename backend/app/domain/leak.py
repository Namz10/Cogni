"""Deterministic floor of the leak check (N1, spec 11.2). Prism handles paraphrase and translation."""

from __future__ import annotations

from collections.abc import Iterable

from app.domain.text import normalise, words

SEMANTIC_LEAK = 0.70
GENERIC_CUE = "What else mattered in that part?"
GENERIC_QUESTION = "Can you walk me through what you mean by that, with an example?"


def names_an_answer(text: str, answer_terms: Iterable[str]) -> bool:
    """True when every word of any answer term appears in the text."""
    present = set(words(normalise(text)))
    return any((term := set(words(normalise(t)))) and term <= present for t in answer_terms)
