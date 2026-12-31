"""Does Lumen help a reader who taps the page? Every other Lumen test types a question about a book; this one does what people do: it picks a paragraph,
a line or a word, and presses a button or types "explain me this".

Start the app first:  python backend/tests/e2e_server.py 8031 --real
Then:                 python eval/lumen_tap.py http://localhost:8031 [--before] [--only slug,slug] [--spots 4] [--seed 7]
Everything is written to eval/lumen_tap.json. --before asks the way the app did until 31 December 2026, without telling Lumen which words were picked.
"""

import asyncio
import gzip
import json
import random
import re
import secrets
import statistics
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).with_name("lumen_tap.json")
OURS = ["speckled-band", "kabuliwala", "bade-ghar-ki-beti", "meditations-2"]
PARTS = 4  # how far into each book the reader is
TYPED = ["explain me this", "i dont get this", "what is he trying to say", "isko simple mein samjhao", "Why does this matter?", "what's going on here?"]


def option(name: str, default: str = "") -> str:
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def free_books(seed: int) -> list[str]:
    """Books anybody can open here, in an order nobody chose."""
    rows = gzip.open(ROOT / "backend/app/catalogue/english.tsv.gz", "rt", encoding="utf-8").read().splitlines()
    return [f"pg-{r.split(chr(9))[0]}" for r in random.Random(seed).sample(rows, 25)]


def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.?!।])[\"”’']?\s+", text) if len(s.split()) >= 4]


def explained(row: dict) -> bool:
    """An answer, and not just "these pages do not show why this matters"."""
    return bool(row.get("found")) and not re.fullmatch(r"\s*(?:These|The) pages (?:do not|don['’]t) [^.!?]*[.!?]?\s*", row["answer"])


async def one_book(base: str, slug: str, spots: int, seed: int, before: bool, gate: asyncio.Semaphore) -> list[dict] | None:
    dice = random.Random(f"{slug}{seed}")
    async with httpx.AsyncClient(base_url=f"{base}/api/v1", headers={"X-Cogni-Request": "1", "X-Real-IP": secrets.token_hex(6)}, timeout=120) as c:
        (await c.post("/auth/register", json={"handle": "e" + secrets.token_hex(6), "password": secrets.token_urlsafe(12)})).raise_for_status()
        r = await c.post("/library/open", json={"ref": slug})
        if r.status_code >= 400:
            print("not opened:", slug, r.json()["error"]["message"])
            return None
        book = r.json()
        first = (await c.get(f"/library/{slug}/1")).raise_for_status().json()
        parts = min(PARTS, first["sittings"])
        pages = {1: first["pages"]} | {n: (await c.get(f"/library/{slug}/{n}")).raise_for_status().json()["pages"] for n in range(2, parts + 1)}
        places = [(n, i, k, p) for n in pages for i, page in enumerate(pages[n]) for k, p in enumerate(page) if len(p.split()) >= 8]
        chosen = sorted(dice.sample(places, min(spots, len(places))))

        async def ask(n: int, i: int, k: int, how: str, question: str, picked: str = "") -> dict:
            async with gate:
                body = {"question": question, "sitting": n, "spot": [i, k]}
                if picked and before:
                    body["question"] = f"What does “{picked}” mean here?"
                elif picked:
                    body["words"] = picked
                for wait in (4, 10, 0):
                    began = time.time()
                    r = await c.post(f"/books/{book['id']}/doubts", json=body)
                    if r.status_code != 503:
                        break
                    await asyncio.sleep(wait)
                a = r.json()
                return {"book": book["title"], "slug": slug, "part": n, "spot": [i, k], "how": how, "question": body["question"], "words": picked or None, "seconds": round(time.time() - began, 1),
                        **({f: a[f] for f in ("found", "answer", "quote")} if r.status_code == 201 else {"error": a}), "paragraph": pages[n][i][k]}
        rows = []
        for n in range(1, parts + 1):
            jobs = []
            for i, k, p in [(i, k, p) for m, i, k, p in chosen if m == n]:
                lines = sentences(p) or [p]
                hard = max(re.findall(r"[^\W\d_]{4,}", p) or [p.split()[0]], key=len)
                jobs += [ask(n, i, k, "paragraph, What does it mean?", "What does this mean?" if not before else "What does this mean:"),
                         ask(n, i, k, "paragraph, Say it simply", "Say this simply." if not before else "Say this simply:"),
                         ask(n, i, k, "paragraph, typed", dice.choice(TYPED)),
                         ask(n, i, k, "line", "What does this mean?", " ".join(dice.choice(lines).split()[:45])),
                         ask(n, i, k, "word", "What does this mean?", hard)]
            rows += await asyncio.gather(*jobs)
            (await c.post(f"/library/{slug}/{n}/finish?unchecked=true")).raise_for_status()
        return rows


async def main(base: str) -> None:
    before, seed, spots = "--before" in sys.argv, int(option("--seed", "7")), int(option("--spots", "4"))
    gate = asyncio.Semaphore(3)  # with four, Sarvam says "too many" now and then
    if only := option("--only"):
        books = only.split(",")
    else:
        books = list(OURS)
        async with httpx.AsyncClient(base_url=f"{base}/api/v1", headers={"X-Cogni-Request": "1", "X-Real-IP": secrets.token_hex(6)}, timeout=60) as c:
            for slug in free_books(seed):  # the first five that open: some entries are sounds or pictures
                (await c.post("/auth/register", headers={"X-Real-IP": secrets.token_hex(6)}, json={"handle": "e" + secrets.token_hex(6), "password": secrets.token_urlsafe(12)})).raise_for_status()
                try:
                    r = await c.post("/library/open", json={"ref": slug})  # a new reader each time: one reader may open three new books a day
                except httpx.TimeoutException:
                    print(slug, "took longer than a minute to fetch")
                    continue
                print(slug, r.json().get("title") or r.json()["error"]["message"])
                if r.status_code < 400:
                    books.append(slug)
                if len(books) == 9:
                    break
        if len(books) < 9:
            sys.exit(f"only {len(books) - 4} of the 5 free books opened: is the internet up?")
    rows = [r for group in await asyncio.gather(*(one_book(base, s, spots, seed, before, gate) for s in books)) for r in group or []]
    (OUT.with_name("lumen_tap_before.json") if before else OUT).write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for key in ("book", "how"):
        print()
        for name in dict.fromkeys(r[key] for r in rows):
            mine = [r for r in rows if r[key] == name]
            print(f"{sum(explained(r) for r in mine):4} of {len(mine):3}  {name[:70]}")
    times = sorted(r["seconds"] for r in rows)
    print(f"\n{sum(explained(r) for r in rows)} of {len(rows)} explained, {sum('error' in r for r in rows)} errors, median {statistics.median(times):.1f} s, slowest {times[-1]:.1f} s")


sys.stdout.reconfigure(encoding="utf-8")
asyncio.run(main(sys.argv[1]))
