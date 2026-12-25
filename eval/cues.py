"""Do ideas come with a question that can be answered days later? Live, under Rs 1. Writes eval/cues.json.

Counts the ideas that lost their own question to the leak check and fell back to a vague one. Prints every question, to be read.
"""

import asyncio

from _live import ROOT, run, save

from app.agents import archivist  # noqa: E402
from app.domain.leak import GENERIC_CUE  # noqa: E402
from app.sarvam.gateway import Caller  # noqa: E402

PASSAGES = [("01_meditations_en", "Meditations"), ("02_walden_en", "Walden"), ("04_on_liberty_en", "On Liberty"), ("05_hindi_essay_hi", "Hindi essay"), ("03_art_of_war_en", "The Art of War")]


async def one(stem: str, title: str) -> dict:
    ctx = archivist.Context(Caller(), {41: (ROOT / "eval" / "passages" / f"{stem}.txt").read_text(encoding="utf-8")}, "absorb", None, [])
    await archivist.extract(ctx, title)
    return {"passage": stem, "ideas": [{"text": i.text, "cue": i.cue, "answer_terms": list(i.answer_terms), "vague": i.cue == GENERIC_CUE} for i in ctx.accepted]}


async def main() -> None:
    rows = await asyncio.gather(*(one(*p) for p in PASSAGES))
    ideas = [i for r in rows for i in r["ideas"]]
    save("cues.json", {"ideas": len(ideas), "vague": sum(i["vague"] for i in ideas), "rows": rows})
    print(f"{sum(i['vague'] for i in ideas)} of {len(ideas)} questions are vague")
    for i in ideas:
        print(f"  {i['cue']}\n      {i['text']} {i['answer_terms']}")


run(main())
