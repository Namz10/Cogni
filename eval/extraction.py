"""Extraction eval (spec 17.2): page photo to checked ideas, live, on 3 English pages and 1 Hindi page.

Uses the app's own Document AI wrapper, Archivist and checks. Costs about Rs 2. Writes eval/extraction.json.
"""

import asyncio
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.agents import archivist  # noqa: E402
from app.db.pool import close_pool, transaction  # noqa: E402
from app.sarvam import docai, prism  # noqa: E402
from app.sarvam.gateway import Caller  # noqa: E402
from app.services import uploads  # noqa: E402

PAGES = [("01_meditations_en", "en-IN", "Meditations", 41), ("02_walden_en", "en-IN", "Walden", 90),
         ("04_on_liberty_en", "en-IN", "On Liberty", 18), ("05_hindi_essay_hi", "hi-IN", "Hindi essay", 7)]
LENSES = [("hunt, on topic", "hunt", "How should I treat people who are rude to me?"),
          ("hunt, off topic", "hunt", "How do I bake sourdough bread?"), ("story", "story", None)]
scores: list[dict] = []


def record(name: str) -> None:
    """Keep every Prism score with its question, to see how close the thresholds are."""
    real = getattr(prism, name)

    async def wrapped(caller, a, b):
        value = await real(caller, a, b)
        scores.append({"check": name, "input": a, "about": b, "noul": round(value, 3)})
        return value
    setattr(prism, name, wrapped)


async def read(stem: str, lang: str) -> tuple[str, float]:
    started = time.perf_counter()
    pdf = uploads.images_to_pdf([uploads.clean_image((ROOT / "eval" / "pages" / f"{stem}.jpg").read_bytes())])
    job = await docai.submit(Caller(), pdf, 1, lang, f"eval-{stem}-{time.time_ns()}")
    while not (s := await docai.status(Caller(), job)).finished:
        if s.failed or time.perf_counter() - started > 60:
            raise RuntimeError(f"{stem}: parse failed or too slow ({s.error_code})")
        await asyncio.sleep(1.5)
    return (await docai.page_texts(Caller(), job))[1], time.perf_counter() - started


async def run(name: str, text: str, page_no: int, title: str, lens: str = "absorb", question: str | None = None) -> dict:
    ctx = archivist.Context(Caller(), {page_no: text}, lens, question, [])
    started = time.perf_counter()
    outcome = await archivist.extract(ctx, title)
    return {"name": name, "outcome": outcome, "seconds": round(time.perf_counter() - started, 1), "proposed": ctx.proposed, "accepted": len(ctx.accepted),
            "rejected": ctx.rejected, "retake": ctx.retake, "keyterms": ctx.keyterms, "ideas": [asdict(i) for i in ctx.accepted],
            "steps": [f"{s} {t}: {x}" for _, s, t, x in ctx.trace.steps]}


async def one_page(stem: str, lang: str, title: str, page_no: int) -> list[dict]:
    text, seconds = await read(stem, lang)
    jobs = [run(stem, text, page_no, title)]
    if stem.startswith("01"):
        jobs += [run(name, text, page_no, title, lens, q) for name, lens, q in LENSES]
    results = list(await asyncio.gather(*jobs))
    results[0]["parse_seconds"] = round(seconds, 1)
    return results


async def main() -> None:
    for name in ("quote_support_noul", "leak_noul", "answers_question_noul"):
        record(name)
    async with transaction() as conn:
        first = (await (await conn.execute("SELECT COALESCE(max(id), 0) AS id FROM api_calls")).fetchone())["id"]
    try:
        groups = await asyncio.gather(*(one_page(*p) for p in PAGES))
        async with transaction() as conn:
            calls = await (await conn.execute(
                """SELECT purpose, count(*)::int AS calls, round(sum(est_inr)::numeric, 5)::float8 AS est_inr,
                          percentile_cont(0.5) WITHIN GROUP (ORDER BY latency_ms)::int AS median_ms, array_agg(DISTINCT status) AS statuses
                   FROM api_calls WHERE id > %s GROUP BY 1 ORDER BY 1""", (first,))).fetchall()
    finally:
        await close_pool()
    result = {"pages": [g[0] for g in groups], "lens_checks": [r for g in groups for r in g[1:]], "api_calls": calls, "prism_scores": scores}
    (ROOT / "eval" / "extraction.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in result["pages"] + result["lens_checks"]:
        print(f"\n## {r['name']}: {r['outcome']} in {r['seconds']} s, parse {r.get('parse_seconds')} s, proposed {r['proposed']}, accepted {r['accepted']}, rejected {r['rejected']}")
        print("   ", " | ".join(r["steps"]), "| terms:", r["keyterms"])
        for i in r["ideas"]:
            print(f"  - [{i['importance']}{' queued' if i['in_queue'] else ''}] {i['text']}\n      quote: {i['quote']} ({i['verify_score']})\n      cue: {i['cue']}")
    print("\nscores below 0.9 or odd:")
    for s in scores:
        if (s["check"] == "quote_support_noul" and s["noul"] < 0.9) or (s["check"] == "leak_noul" and s["noul"] > 0.4) or s["check"] == "answers_question_noul":
            print("  ", s["check"], s["noul"], "|", s["input"][:110], "|", s["about"][:110])
    for c in calls:
        print(c)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
