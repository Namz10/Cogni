"""Turn calibrated probabilities into verdicts, ratings and queue entry (N2, N3, spec 11.3)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

AGAIN, HARD, GOOD, EASY = 1, 2, 3, 4
QUOTE_SUPPORT = 0.85
EASY_GAP_DAYS = 7

# Starting values from the spec, to be replaced by cross-validation in Phase 3.1.
# Saying someone is wrong needs the most certainty.
TAU: dict[str, float] = {
    "recalled": 0.80, "partial": 0.70, "contradicted": 0.90, "absent": 0.80,
    "recalled_after_cue": 0.80, "still_contradicted": 0.90, "could_not_answer": 0.80,
}
_RATINGS: dict[str, int] = {
    "recalled": GOOD, "partial": HARD, "recalled_after_cue": HARD,
    "contradicted": AGAIN, "still_contradicted": AGAIN, "could_not_answer": AGAIN,
}
_SHAKY = frozenset({"partial", "contradicted", "still_contradicted", "could_not_answer"})


@dataclass(frozen=True)
class Judgement:
    label: str
    probability: float
    threshold: float


def judge(probabilities: Mapping[str, float]) -> Judgement:
    top = max(probabilities, key=probabilities.__getitem__)
    p = probabilities[top]
    return Judgement(top if p >= TAU[top] else "unsure", p, TAU[top])


def rating(label: str, *, gap_days: float = 0, reasoned: bool = False) -> int | None:
    """None means no update: silence and doubt are not evidence of forgetting."""
    if label == "recalled" and reasoned and gap_days >= EASY_GAP_DAYS:
        return EASY
    return _RATINGS.get(label)


def should_queue(importance: int, label: str | None = None) -> bool:
    """Only core ideas and ones shown to be shaky are scheduled; the rest wait in the Vault."""
    return importance == 3 or label in _SHAKY
