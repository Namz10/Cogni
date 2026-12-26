"""Build the library: complete public-domain works, cut into sittings of two or three minutes.

Each sitting goes through the real Archivist once, here, so a reader never waits or pays for it. Everything after
"close the book" runs live. Usage: python scripts/make_library.py <folder of source texts> [slug ...]. Costs about Rs 4.
A second run keeps every sitting that already has enough ideas and only fills the thin ones. --fresh starts over.
Sources and rights are in backend/app/library/SOURCES.md.
"""

import asyncio
import json
import re
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.agents import archivist  # noqa: E402
from app.db.pool import close_pool  # noqa: E402
from app.domain.text import WORD  # noqa: E402
from app.errors import AppError  # noqa: E402
from app.sarvam.gateway import Caller  # noqa: E402

OUT = ROOT / "backend" / "app" / "library"
ENOUGH = 3  # ideas that make a sitting worth retelling
WORDS = 480  # two to three minutes at an easy pace
BOOKS = {
    "speckled-band": {"title": "The Speckled Band", "author": "Arthur Conan Doyle", "year": 1892, "lang": "en-IN", "lens": "story", "file": "holmes.txt",
                      "start": "On glancing over my notes of the seventy odd cases", "end": "weigh very heavily upon my conscience.”",
                      "hook": "A woman hears a low whistle in the night. Two years ago, her sister heard it too."},
    "kabuliwala": {"title": "The Cabuliwallah", "author": "Rabindranath Tagore", "year": 1916, "lang": "en-IN", "lens": "story", "file": "tagore.txt",
                   "start": "My five years' old daughter Mini", "end": "met again with his only child.",
                   "hook": "A fruit seller from Kabul, a chatty five-year-old, and a joke only the two of them share."},
    "bade-ghar-ki-beti": {"title": "बड़े घर की बेटी", "author": "प्रेमचंद", "year": 1917, "lang": "hi-IN", "lens": "story", "file": "hindi.txt", "start": "बेनीमाधव सिंह गौरीपुर-गाँव", "end": "",
                          "hook": "एक कटोरी घी से शुरू हुआ झगड़ा, जो पूरा घर तोड़ सकता है।"},
    "meditations-2": {"title": "Meditations, Book II", "author": "Marcus Aurelius", "year": 1862, "lang": "en-IN", "lens": "absorb", "file": "meditations.txt",
                      "start": "Begin the morning by saying to thyself", "end": "nothing is evil which is according to nature.",
                      "hook": "An emperor's private notes on getting out of bed and facing people."},
}


def paragraphs(book: dict, folder: Path) -> list[str]:
    text = (folder / book["file"]).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    if book["start"]:
        # Line breaks fall anywhere in the source, so look for the words with any space between them.
        start = re.search(r"\s+".join(map(re.escape, book["start"].split())), text)
        assert start, book["title"]
        text = text[start.start():]
        end = re.search(r"\s+".join(map(re.escape, book["end"].split())), text)
        assert end, book["title"]
        text = text[:end.end()] if book["end"] else text
    text = re.sub(r"\[(?:Illustration[^\]]*|[A-Z]|\d+)\]", "", text).replace("_", "").replace("\u200b", "")
    return [p for p in (" ".join(p.split()) for p in re.split(r"\n\s*\n", text)) if WORD.search(p) and not re.fullmatch(r"\(.{1,3}\)", p)]


def size(ps: list[str]) -> int:
    return sum(len(p.split()) for p in ps)


def split_long(p: str, limit: int) -> list[str]:
    if len(p.split()) <= limit:
        return [p]
    out, now = [], ""
    for s in re.split(r"(?<=[.!?।”])\s+(?=\S)", p):
        if now and len((now + " " + s).split()) > limit:
            out.append(now)
            now = s
        else:
            now = f"{now} {s}".strip()
    return [*out, now]


def sittings(ps: list[str]) -> list[list[list[str]]]:
    """Even cuts at paragraph ends, each sitting then halved into two pages."""
    ps = [q for p in ps for q in split_long(p, 220)]
    count = max(1, round(size(ps) / WORDS))
    each, groups, done = size(ps) / count, [[]], 0
    for p in ps:
        n = len(p.split())
        if groups[-1] and len(groups) < count and done + n / 2 > each * len(groups):
            groups.append([])
        groups[-1].append(p)
        done += n
    out = []
    for g in groups:
        cut = min(range(1, len(g)), key=lambda i: abs(size(g[:i]) - size(g) / 2)) if len(g) > 1 else 1
        out.append([g[:cut], g[cut:]] if g[cut:] else [split_long(g[0], len(g[0].split()) // 2 + 20)[:1], split_long(g[0], len(g[0].split()) // 2 + 20)[1:]])
    return out


async def read(book: dict, n: int, pages: list[list[str]], gate: asyncio.Semaphore) -> dict:
    async with gate:
        for attempt in range(3):
            ctx = archivist.Context(Caller(), {2 * n + 1 + i: "\n\n".join(p) for i, p in enumerate(pages)}, book["lens"], None, [], can_ask_retake=False)
            try:
                await archivist.extract(ctx, book["title"])
            except AppError as e:
                print("  retry", book["title"], n + 1, e.code, flush=True)
            if len(ctx.accepted) >= ENOUGH or attempt == 2:
                break
    print(f"  {book['title']} {n + 1}: {size([*pages[0], *pages[1]])} words, {len(ctx.accepted)} ideas, {ctx.proposed} proposed, {ctx.rejected}", flush=True)
    return {"pages": pages, "words": size([*pages[0], *pages[1]]), "ideas": [asdict(i) for i in ctx.accepted], "keyterms": ctx.keyterms,
            "rejected_count": ctx.rejected_count, "proposed": ctx.proposed, "rejected": ctx.rejected, "trace": ctx.trace.steps}


def built(slug: str, cut: list[list[list[str]]]) -> list[dict | None]:
    """The sittings an earlier run finished, if the text is still cut the same way."""
    path = OUT / f"{slug}.json"
    parts = json.loads(path.read_text(encoding="utf-8"))["parts"] if path.exists() and "--fresh" not in sys.argv else []
    return [next((p for p in parts if p["pages"] == pages and len(p["ideas"]) >= ENOUGH), None) for pages in cut]


async def main(folder: Path, wanted: list[str]) -> None:
    gate = asyncio.Semaphore(2)  # each sitting makes up to eight checks at once; more than two together meets the rate limit
    try:
        async def one(slug: str) -> None:
            book = BOOKS[slug]
            cut = sittings(paragraphs(book, folder))
            have = built(slug, cut)

            async def part(n: int, pages: list[list[str]]) -> dict:
                return have[n] or await read(book, n, pages, gate)

            parts = await asyncio.gather(*(part(n, p) for n, p in enumerate(cut)))
            data = {k: book[k] for k in ("title", "author", "year", "lang", "lens", "hook")} | {"parts": parts}
            (OUT / f"{slug}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        OUT.mkdir(exist_ok=True)
        await asyncio.gather(*(one(s) for s in wanted or BOOKS))
    finally:
        await close_pool()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    source = Path(sys.argv[1])
    if "--cut" in sys.argv:  # show the cuts, call nothing
        for slug, b in BOOKS.items():
            cut = sittings(paragraphs(b, source))
            print(slug, len(cut), [size([*p[0], *p[1]]) for p in cut], "|", cut[0][0][0][:60], "...", cut[-1][1][-1][-60:])
    else:
        from _localdb import use_local_database

        use_local_database()
        asyncio.run(main(source, [a for a in sys.argv[2:] if a in BOOKS]))
