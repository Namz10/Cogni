"""Which ideas does the Archivist pick from a famous story, and are they the ones a friend would tell? Real books, real Sarvam.

python eval/ideas.py [name]. About Rs 1 a part. Writes eval/ideas.json; a person who knows the book has to read it. The four bundled books are not here: their ideas are chosen by hand.
"""

import json
import sys
import time

import _live
from app.agents import archivist
from app.sarvam import translate
from app.sarvam.gateway import Caller
from app.services import library

CASES = [("pg-1342", 1), ("pg-1342", 3), ("pg-43", 2), ("pg-345", 5), ("pg-1400", 2), ("pg-34901", 3), ("pg-64317", 2), ("pg-1661", 4)]
CACHE = _live.ROOT / "scratch" / "eval-books"


async def book(ref: str) -> dict:
    CACHE.mkdir(parents=True, exist_ok=True)
    kept = CACHE / f"{ref}.json"
    if not kept.exists():
        work, parts = await library._fetch(ref)
        kept.write_text(json.dumps({**work, "parts": [p.pages for p in parts[:12]]}, ensure_ascii=False), encoding="utf-8")
    return json.loads(kept.read_text(encoding="utf-8"))


async def one(ref: str, n: int) -> dict:
    work = await book(ref)
    first = (n - 1) * 2 + 1
    pages = {first + i: "\n\n".join(p) for i, p in enumerate(work["parts"][n - 1])}
    ctx = archivist.Context(Caller(), pages, work["lens"], None, [], can_ask_retake=False)
    start = time.perf_counter()
    how = await archivist.extract(ctx, work["title"])
    took = time.perf_counter() - start
    best = library._best(ctx.accepted, pages)
    hindi = await translate.ideas(Caller(), work["title"], best, "hi-IN")
    return {"book": work["title"], "part": n, "how": how, "seconds": round(took, 1), "rejected": ctx.rejected, "ideas": [{**{k: i[k] for k in ("text", "quote", "cue", "importance")}, "hindi": h} for i, h in zip(best, hindi, strict=True)]}


async def main() -> None:
    rows = [await one(*c) for c in CASES if len(sys.argv) < 2 or c[0] == sys.argv[1]]
    for r in rows:
        print(f"\n== {r['book']} part {r['part']}: {r['how']}, {r['seconds']}s, rejected {r['rejected']}")
        for i in r["ideas"]:
            print(f"  [{i['importance']}] {i['text']}\n      ? {i['cue']}\n      “{i['quote']}”\n      {i['hindi']}")
    if len(sys.argv) < 2:
        _live.save("ideas.json", rows)

if __name__ == "__main__":
    _live.run(main())
