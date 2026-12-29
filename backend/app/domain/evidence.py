"""Turn calibrated probabilities into verdicts, ratings and queue entry (N2, N3, spec 11.3)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

AGAIN, HARD, GOOD, EASY = 1, 2, 3, 4
QUOTE_SUPPORT = 0.85
EASY_GAP_DAYS = 7

# Chosen by leave-one-passage-out cross-validation on 61 labels, then checked on 123 fresh ones: 102 of 104 decided were right, with no
# false "contradicted" (eval/results.md). "contradicted" is deliberately stricter than the data asks for: saying someone is wrong needs
# more certainty. The three after-a-question labels are only met in checks
# made before 28 December 2026, which asked questions, and in reviews.
TAU: dict[str, float] = {
    "recalled": 0.55, "partial": 0.55, "contradicted": 0.70, "absent": 0.55,
    "recalled_after_cue": 0.55, "still_contradicted": 0.70, "could_not_answer": 0.55,
}
# Torn between "recalled" and "partial" still means it came up, so the reader gets credit instead of "can't tell". On the 184 labels this
# moves 8 of the 10 undecided ideas a reader did tell, and none that they left out (highest sum among those: 0.62).
CAME_UP = 0.70
# Which credit. Prism is shy of "recalled" when someone tells it in their own words, yet nearly never considers it for a real half: on the
# same labels, typed and spoken, the ten true halves reach 0.17 at most, and what was told whole starts at 0.28.
WHOLE = 0.25
_RATINGS: dict[str, int] = {
    "recalled": GOOD, "partial": HARD, "recalled_after_cue": HARD,
    "contradicted": AGAIN, "still_contradicted": AGAIN, "could_not_answer": AGAIN,
}
_HAD = frozenset({None, "recalled", "recalled_after_cue"})


@dataclass(frozen=True)
class Judgement:
    label: str
    probability: float
    threshold: float


def judge(probabilities: Mapping[str, float]) -> Judgement:
    top = max(probabilities, key=probabilities.__getitem__)
    p, recalled = probabilities[top], probabilities.get("recalled", 0)
    came_up = recalled + probabilities.get("partial", 0)
    if (came_up >= CAME_UP and p < TAU["recalled"]) or (top == "partial" and p >= TAU[top]):
        return Judgement("recalled", came_up, CAME_UP) if recalled >= WHOLE else Judgement("partial", came_up, CAME_UP)
    return Judgement(top, p, TAU[top]) if p >= TAU[top] else Judgement("unsure", p, TAU[top])


def rating(label: str, *, gap_days: float = 0, reasoned: bool = False) -> int | None:
    """None means no update: silence and doubt are not evidence of forgetting."""
    if label == "recalled" and reasoned and gap_days >= EASY_GAP_DAYS:
        return EASY
    return _RATINGS.get(label)


def should_queue(importance: int, label: str | None = None) -> bool:
    """Everything that slipped comes back as a question, and so do the main ideas. A small one they already had is left alone."""
    return importance == 3 or label not in _HAD
