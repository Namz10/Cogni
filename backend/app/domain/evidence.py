"""Turn calibrated probabilities into verdicts, ratings and queue entry (N2, N3, spec 11.3)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

AGAIN, HARD, GOOD, EASY = 1, 2, 3, 4
QUOTE_SUPPORT = 0.85
EASY_GAP_DAYS = 7

# From leave-one-passage-out cross-validation on 61 labels (eval/tune.py). "contradicted" is deliberately stricter
# than the data asked for: saying someone is wrong needs more certainty. The three after-a-question labels copy their
# free-recall counterparts and have not been measured yet.
TAU: dict[str, float] = {
    "recalled": 0.55, "partial": 0.55, "contradicted": 0.70, "absent": 0.55,
    "recalled_after_cue": 0.55, "still_contradicted": 0.70, "could_not_answer": 0.55,
}
_RATINGS: dict[str, int] = {
    "recalled": GOOD, "partial": HARD, "recalled_after_cue": HARD,
    "contradicted": AGAIN, "still_contradicted": AGAIN, "could_not_answer": AGAIN,
}
MAX_PROBES = 3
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


def choose_probes(findings: Iterable[tuple[str, int, str]]) -> list[str]:
    """Which ideas the student asks about, from (idea id, importance, label). Silence on a minor idea is never chased."""
    core = {"contradicted": 0, "unsure": 1, "absent": 2, "partial": 3}
    supporting = {"contradicted": 4, "partial": 5, "unsure": 6}
    ranked = [(rank, n, idea) for n, (idea, importance, label) in enumerate(findings)
              if (rank := (core if importance == 3 else supporting).get(label)) is not None]
    return [idea for _, _, idea in sorted(ranked)[:MAX_PROBES]]
