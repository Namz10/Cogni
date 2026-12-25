"""How a review is asked and what counts as evidence (spec 7.5, 11.3)."""

from __future__ import annotations

from app.domain.evidence import AGAIN, GOOD, HARD

FORMS = ("what", "why", "example", "use")
_EXTRA = {"what": "", "why": " Say why, too.", "example": " Give an example.", "use": " How would you use it?"}
SELF_RATINGS = {"forgot": AGAIN, "partly": HARD, "kept": GOOD}


def question(cue: str, times_reviewed: int) -> tuple[str, str]:
    """The same idea is asked a different way each time, without any new hint about the answer."""
    form = FORMS[times_reviewed % len(FORMS)]
    return form, cue + _EXTRA[form]


def label_for_review(label: str) -> str:
    """Asked directly, saying nothing about the idea is a failed recall. In a free retelling it isn't."""
    return "could_not_answer" if label == "absent" else label
