"""Leave-one-passage-out cross-validation of the verdict thresholds, and eval/results.md. No API calls: it reads what the other evals saved.

Two numbers only, so there is little to overfit: one for "contradicted" and one for the rest. In each fold they are picked on the
other passages (most verdicts right, with a decided-but-wrong verdict costing 4 right ones), then scored on the passage left out.
"""

import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "backend"))
from app.domain.evidence import CAME_UP, TAU, judge  # noqa: E402

LABELS = ("recalled", "partial", "contradicted", "absent")


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


GRADING = load("grading.json")
ROWS, SUMMARY = GRADING["rows"], GRADING["summary"]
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


def share(a, b):
    return f"{a} of {b} ({100 * a / b:.0f}%)"


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(map(str, r)) + " |" for r in rows)])


def cross_validate():
    folds, total = [], [0, 0, 0]
    for p in sorted({r["passage"] for r in ROWS}):
        t = pick([r for r in ROWS if r["passage"] != p])
        held_out = [r for r in ROWS if r["passage"] == p]
        got = outcome(held_out, *t)
        total = [a + b for a, b in zip(total, got, strict=True)]
        folds.append((p, len(held_out), f"{t[0]:.2f} / {t[1]:.2f}", got[0], got[1], len(held_out) - got[0] - got[1], got[2]))
    return folds, total


def grader(name, group="all"):
    s = SUMMARY[name][group]
    return share(s["top_choice_right"], s["labels"]), share(s["decided"], s["labels"]), share(s["decided_right"], s["decided"]), s["false_contradicted"]


def calibration():
    """When Prism says 90%, is it right about 90% of the time?"""
    out = []
    for low, high in ((0, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 0.97), (0.97, 1.01)):
        some = [(max(r["prism"].values()), max(r["prism"], key=r["prism"].get) == r["truth"]) for r in ROWS if low <= max(r["prism"].values()) < high]
        if some:
            out.append((f"{low:.0%} to {min(high, 1):.0%}", len(some), f"{sum(p for p, _ in some) / len(some):.0%}", f"{sum(ok for _, ok in some) / len(some):.0%}"))
    return out


def confusion():
    seen = Counter((r["truth"], {"unsure": "can't tell"}.get(label := judge(r["prism"]).label, label)) for r in ROWS)
    return [(f"**{t}**", *(seen[t, p] for p in (*LABELS, "can't tell"))) for t in LABELS]


def came_up():
    """What the rule for a tie between "recalled" and "partial" does: the ideas it turns from "can't tell" into "partly", by their true label."""
    tied = [r for r in ROWS if judge(r["prism"]).label == "partial" and r["prism"]["partial"] < TAU["partial"]]
    return Counter(r["truth"] for r in tied)


def in_every_language(rows):
    said = Counter("right" if label == truth else "partly" if (truth, label) == ("recalled", "partial") else "can't tell" if label == "unsure" else "wrong"
                   for r in rows for truth, label in r.get("labels", {}).items())
    unsure = said["can't tell"]
    aloud = sum(r.get("reply_in_language", False) for r in rows)
    return (f"{len(rows)} languages, 3 ideas each: {said['right']} of {said.total()} right, {said['partly']} remembered ideas shown as \"partly\", {unsure} can't tell, "
            f"{said['wrong']} wrong. Axo answered out loud, in the reader's language, in {aloud} of {len(rows)}")


def library():
    works = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE.parent / "backend" / "app" / "library").glob("*.json"))]
    parts = [p for w in works for p in w["parts"]]
    why = Counter()
    for p in parts:
        why.update(p["rejected"])
    return works, parts, why


def write():
    folds, cv = cross_validate()
    fresh, first = (SUMMARY["prism"][k] for k in ("fresh", "first"))
    new = [r for r in ROWS if r["set"] == "fresh" and r["passage"] not in {x["passage"] for x in ROWS if x["set"] == "first"}]
    works, parts, why = library()
    proposed, kept = sum(p["proposed"] for p in parts), sum(len(p["ideas"]) for p in parts)
    speech, languages = load("stt.json"), load("languages.json")
    terms = sum(len(r["terms"]) for r in speech)
    names = {"span": "the quote is not on the page", "support": "the quote doesn't back the idea up", "repeat": "already refused once", "duplicate": "same as another idea", "over_limit": "true, but more than a sitting needs"}
    text = f"""# How well does Cogni judge?

Written by `python eval/tune.py` from saved runs. Live calls to Sarvam, 25 to 27 December 2026.

**Read this first.** Claude wrote every label, before seeing any model output. No person has checked them. The voices are synthetic. The sets are small,
so a difference of two or three answers means little.

## Did the reader keep the idea?

{len(ROWS)} labels: {len({r["passage"] for r in ROWS})} passages (essays, a story, a Hindi essay, a note written for this test), retold in English, Hindi and both at once.
"Decided" leaves out the times the grader said it can't tell.

{table(("Grader", "Top choice right", "Decided", "Right when decided", "Wrongly said \"contradicted\""), [
    ("**Prism, the reader's own words** (in the app)", *grader("prism")), ("Prism, after Bulbul spoke them and Saaras wrote them down", *grader("prism_heard")),
    ("Prism, on an English translation", *grader("prism_english")), ("`sarvam-105b` picking a label", *grader("chat"))])}

**The fairest number.** The app's thresholds were chosen on the first {first["labels"]} labels. The other {fresh["labels"]} were written later and chose nothing.
On those, Prism decided {share(fresh["decided"], fresh["labels"])} and was right on {share(fresh["decided_right"], fresh["decided"])}, with {fresh["false_contradicted"]} false "contradicted".
{len(new)} of them are about passages the thresholds had never met.

{table(("Language", "Labels", "Top choice right", "Right when decided", "The same, spoken"), [
    (n, SUMMARY["prism"][k]["labels"], *(grader("prism", k)[i] for i in (0, 2)), grader("prism_heard", k)[2]) for k, n in (("en", "English"), ("hi", "Hindi"), ("mix", "Hindi and English mixed"))])}

### What it says against what is true

{table(("Truth", *LABELS, "can't tell"), confusion())}

Since 27 December a tie counts. When "recalled" and "partial" together reach {CAME_UP:.2f}, but neither is sure alone, the reader sees "partly", because the idea did come up.
Here that covers {came_up().total()} ideas: {came_up()["recalled"]} the reader did recall, {came_up()["partial"]} they recalled in part and {came_up()["absent"] + came_up()["contradicted"]} they left out or got wrong.
The bar was picked on these same labels, so expect a little less on new ones. Only the table just above uses the rule. The other numbers on this page leave it out.

### Is a high score worth trusting?

{table(("Prism's score", "Answers", "Average score", "Actually right"), calibration())}

### Thresholds, cross-validated

Each passage is scored with thresholds picked on the others (general / contradicted). Held out in turn: **{cv[0]} right, {cv[1]} wrong, {len(ROWS) - cv[0] - cv[1]} can't tell, {cv[2]} false "contradicted"**.
The app uses {TAU["recalled"]:.2f} / {TAU["contradicted"]:.2f}. Picking on everything would give {" / ".join(f"{x:.2f}" for x in pick(ROWS))}, so they stay as they are{"" if pick(ROWS) == (TAU["recalled"], TAU["contradicted"]) else ": the difference is within the noise, and telling a reader they are wrong should need more certainty"}.

{table(("Passage left out", "Labels", "Thresholds", "Right", "Wrong", "Can't tell", "False contradicted"), folds)}

## Are the ideas really on the page?

The built-in library went through the same page reader as a photo: {len(works)} works, {len(parts)} sittings. It proposed {proposed} ideas over all readings, and
**{kept} are in the books**. For the three stories, ideas that passed every check in either of two readings were pooled, and the six that plain retellings mention most were kept.
{len([1 for p in parts if len(p["ideas"]) >= 3])} of {len(parts)} sittings have three or more. Code checks that each quote is on the page, word for word; Prism checks that the quote backs the idea up.

{table(("Refused because", "Ideas"), [(names.get(k, k), n) for k, n in why.most_common()])}

A few ideas were refused in runs that were rate limited, so the reasons do not add up exactly.

## The rest

{table(("What", "Result", "Script"), [
    ("Names from the book heard correctly", f"{sum(len(r['with']['found']) for r in speech)} of {terms} with the book's own terms, {sum(len(r['without']['found']) for r in speech)} without. Too easy with a synthetic voice to show much", "`stt.py`"),
    ("The whole loop in every language", in_every_language(languages), "`languages.py`")])}

## What these numbers can't tell you

- How it does with a real voice, in a real room, on a real phone.
- Whether people agree with the labels, or with each other.
- Whether anyone remembers more a month later. Nobody has used it for a month.
"""
    (HERE / "results.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    write()
