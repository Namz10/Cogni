"""Put the hand-chosen ideas and questions of Cogni's own four works into the library, after the app's own checks.

A story's first check decides whether a reader trusts the second, so these four don't rely on what a model happens to pick.
scripts/ideas/<book>.txt            part|page|importance|kind|idea|quote|cue|answer terms
scripts/ideas/questions/<book>.txt  part|question in English|question in Hindi|part that answers it|the line that does

Each quote must be on its page, and no cue may give its answer away. Low support from Prism is printed for a person to look at: a line of
dialogue often needs the line before it. Answers are kept in scratch/, so a second run costs nothing. Usage: python scripts/library_ideas.py
"""

import asyncio
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "scripts")]
from app.agents.archivist import Idea  # noqa: E402
from app.db.pool import close_pool  # noqa: E402
from app.domain.leak import names_an_answer  # noqa: E402
from app.domain.pages import idea_caps  # noqa: E402
from app.domain.verifier import verify_quote  # noqa: E402
from app.errors import AppError  # noqa: E402
from app.sarvam import prism  # noqa: E402
from app.sarvam.gateway import Caller  # noqa: E402

LIBRARY, IDEAS, KEPT = ROOT / "backend/app/library", ROOT / "scripts/ideas", ROOT / "scratch/library_ideas.json"
LOW_SUPPORT, LEAK = 0.12, 0.78
FOOTNOTES = ("Xenophon, Mem.", "Perhaps it should be, ", "Or it may mean, ", "See Cicero", "Pindar, in the", "See Gataker")  # the translator's
MISPRINTS = (("the Russians, she English", "the Russians, the English"), ("impression of a little band", "impression of a little hand"),
             ("“Ali,” he said", "“Ah,” he said"), ('"Ali," he said', '"Ah," he said'), ("+ ", " "), (";+", ";"))
seen: dict[str, float] = json.loads(KEPT.read_text(encoding="utf-8")) if KEPT.exists() else {}


def rows(path: Path) -> list[list[str]]:
    return [line.split("|") for line in path.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]


def mend(paragraph: str) -> str:
    for wrong, right in MISPRINTS:
        paragraph = paragraph.replace(wrong, right)
    return paragraph


async def ask(kind: str, a: str, b: str) -> float:
    key = f"{kind}|{a}|{b}"
    for wait in (2, 10, 20, 40, 60, 60):
        if key in seen:
            return seen[key]
        try:
            seen[key] = await (prism.quote_support_noul if kind == "s" else prism.leak_noul)(Caller(), a, b)
            KEPT.write_text(json.dumps(seen, ensure_ascii=False), encoding="utf-8")
        except AppError:
            await asyncio.sleep(wait)
    raise SystemExit("Sarvam stays busy. Run it again later: what was answered is kept.")


async def one(row: list[str], pages: list[list[str]], problems: list[str]) -> Idea | None:
    part, page, importance, kind, text, quote, cue, answers = row
    terms = [t.strip() for t in answers.split(";")]
    found = verify_quote(quote, "\n\n".join(pages[int(page) - 1]))
    if not found.ok:
        problems.append(f"not on the page ({found.reason}): {quote}")
        return None
    if (support := await ask("s", found.matched, text)) < LOW_SUPPORT:
        print(f"  look at this one, support {support:.2f}: {text} | {found.matched[:90]}")
    if (leak := await ask("l", cue, text)) >= LEAK or names_an_answer(cue, terms):
        problems.append(f"the cue gives it away ({leak:.2f}): {cue} | {text}")
    return Idea(text, found.matched, 2 * (int(part) - 1) + int(page), kind, int(importance), int(importance) == 3, cue, terms, round(found.score, 2))


async def book(path: Path, problems: list[str]) -> None:
    work = json.loads((LIBRARY / f"{path.stem}.json").read_text(encoding="utf-8"))
    parts = work["parts"]
    for part in parts:
        part["pages"] = [[mend(p) for p in page if not p.startswith(FOOTNOTES)] for page in part["pages"]]
        part["words"] = sum(len(p.split()) for page in part["pages"] for p in page)
    if path.stem == "meditations-2" and not parts[0]["pages"][0][0].startswith("1. "):
        parts[0]["pages"][0][0] = "1. " + parts[0]["pages"][0][0]  # the source numbers every paragraph but this one
    chosen: dict[int, list[Idea]] = {}
    for row in rows(path):
        if idea := await one(row, parts[int(row[0]) - 1]["pages"], problems):
            chosen.setdefault(int(row[0]), []).append(idea)
    for n, en, hi, at, quote in rows(IDEAS / "questions" / path.name):
        page_no, line = None, None
        for k, page in enumerate(parts[int(at) - 1]["pages"] if at else [], 1):
            if (found := verify_quote(quote, "\n\n".join(page))).ok:
                page_no, line = 2 * (int(at) - 1) + k, found.matched
        if at and (page_no is None or int(at) <= int(n)):
            problems.append(f"no such line ahead: {quote}")
        parts[int(n) - 1]["question"] = {"en-IN": en, "hi-IN": hi, "page_no": page_no, "quote": line}
    for n, part in enumerate(parts, 1):
        ideas = chosen.get(n, [])
        most, core = idea_caps(len(part["pages"]))
        if not 3 <= len(ideas) <= most or sum(i.in_queue for i in ideas) > core:
            problems.append(f"{path.stem} part {n}: {len(ideas)} ideas, {sum(i.in_queue for i in ideas)} of them main")
        part.update(ideas=[asdict(i) for i in ideas], proposed=len(ideas), rejected_count=0, rejected={},
                    trace=[["editor", 1, "choose_ideas", f"{len(ideas)} ideas chosen ahead of time, each checked against the page"]])
    if not problems:
        (LIBRARY / path.name.replace(".txt", ".json")).write_text(json.dumps(work, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


async def main() -> None:
    problems: list[str] = []
    for path in sorted(IDEAS.glob("*.txt")):
        print(path.stem)
        await book(path, problems)
    await close_pool()
    sys.exit("\n".join(problems) if problems else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    from _localdb import use_local_database

    use_local_database()
    asyncio.run(main())
