"""Choose verdict thresholds by leave-one-passage-out cross-validation on eval/grading.json. No API calls.

Two numbers only, so there is little to overfit: one for "contradicted" and one for the rest. In each fold they are picked on the
other passages (most verdicts right, with a decided-but-wrong verdict costing 4 right ones), then scored on the passage left out.
"""

import json
from itertools import product
from pathlib import Path

ROWS = json.loads((Path(__file__).parent / "grading.json").read_text(encoding="utf-8"))["rows"]
GRID = [n / 100 for n in range(40, 96, 5)]
WRONG_COSTS = 4


def outcome(rows, general, contradicted):
    right = wrong = false_contradicted = 0
    for r in rows:
        top = max(r["prism"], key=r["prism"].get)
        if r["prism"][top] >= (contradicted if top == "contradicted" else general):
            right += top == r["truth"]
            wrong += top != r["truth"]
            false_contradicted += top == "contradicted" != r["truth"]
    return right, wrong, false_contradicted


def pick(rows):
    # On a tie, the stricter pair wins.
    return max(product(GRID, GRID), key=lambda t: (outcome(rows, *t)[0] - WRONG_COSTS * outcome(rows, *t)[1], *t))


total = [0, 0, 0]
for p in sorted({r["passage"] for r in ROWS}):
    t = pick([r for r in ROWS if r["passage"] != p])
    held_out = [r for r in ROWS if r["passage"] == p]
    got = outcome(held_out, *t)
    total = [a + b for a, b in zip(total, got, strict=True)]
    print(f"held out {p:12} thresholds {t}: right {got[0]}, wrong {got[1]}, unsure {len(held_out) - got[0] - got[1]}, false contradicted {got[2]}")
print(f"held-out total: right {total[0]}, wrong {total[1]}, unsure {len(ROWS) - total[0] - total[1]} of {len(ROWS)}, false contradicted {total[2]}")
print("picked on all passages:", pick(ROWS), outcome(ROWS, *pick(ROWS)))
for lang in ("en", "hi", "mix"):
    print(lang, outcome([r for r in ROWS if r["lang"] == lang], *pick(ROWS)), "of", sum(r["lang"] == lang for r in ROWS))
print("top scores of the contradicted labels:", sorted(round(max(r["prism"].values()), 2) for r in ROWS if r["truth"] == "contradicted"))
print("wrong top choices:", [(r["truth"], max(r["prism"], key=r["prism"].get), round(max(r["prism"].values()), 2), r["lang"]) for r in ROWS if max(r["prism"], key=r["prism"].get) != r["truth"]])
