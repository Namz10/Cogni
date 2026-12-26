"""Grading eval (spec 17.1). Live, about Rs 20, nearly all of it the synthetic voice. Writes eval/grading.json; `python eval/tune.py` turns it into results.md.

Four ways to grade the same labels: Prism on the reader's own words, Prism after those words were spoken by Bulbul and heard by Saaras
(what a reader really goes through), Prism on an English version, and sarvam-105b choosing a label. Nothing is tuned here.
"""

import asyncio
import json
from collections import Counter

from _live import ROOT, run, save

from app.domain.evidence import judge  # noqa: E402
from app.sarvam import prism, stt, tts  # noqa: E402
from app.sarvam.gateway import Caller, gateway  # noqa: E402

NAMES = {"r": "recalled", "p": "partial", "c": "contradicted", "a": "absent"}
ME = Caller()
TOOL = {"type": "function", "function": {"name": "grade", "description": "Give one label per idea, in order", "parameters": {
    "type": "object", "required": ["labels"], "properties": {"labels": {"type": "array", "items": {"type": "string", "enum": list(NAMES.values())}}}}}}


async def to_english(text: str) -> str:
    r = await gateway.chat(ME, purpose="eval_translate", temperature=0, max_tokens=600, messages=[
        {"role": "system", "content": "Translate into plain English, sentence by sentence. Keep mistakes and vagueness exactly as they are. Reply with the translation only."},
        {"role": "user", "content": text}])
    return r.content


async def chat_grade(retelling: str, ideas: list[dict]) -> list[str]:
    listed = "\n".join(f'{n}. {i["text"]} (Source quote: "{i["quote"]}")' for n, i in enumerate(ideas, 1))
    r = await gateway.chat(ME, purpose="eval_grade", temperature=0, max_tokens=300, tools=[TOOL], tool_choice={"type": "function", "function": {"name": "grade"}}, messages=[
        {"role": "system", "content": "Grade how a reader's retelling treats each idea.\n" + "\n".join(f"{k}: {v}" for k, v in prism.RECALL_CRITERIA.items())},
        {"role": "user", "content": f"Retelling: {retelling}\n\nIdeas:\n{listed}"}])
    labels = json.loads(r.tool_calls[0].arguments)["labels"]
    return labels if len(labels) == len(ideas) else ["unsure"] * len(ideas)


async def spoken(text: str, lang: str) -> str:
    audio = await tts.speak(ME, text, "en-IN" if lang == "en" else "hi-IN")
    return (await stt.transcribe(ME, audio, "mp3")).text


async def one(passage: dict, told: dict, gate: asyncio.Semaphore) -> list[dict]:
    ideas = [{"id": str(n), "text": t, "quote": q} for n, (t, q) in enumerate(passage["ideas"])]

    async def by_prism(text: str) -> dict:
        return await prism.judge_ideas(ME, book_title=passage["title"], lens=passage.get("lens", "absorb"), retelling=text, ideas=ideas)

    async with gate:
        heard = await spoken(told["text"], told["lang"])
        english = told["text"] if told["lang"] == "en" else await to_english(told["text"])
        own, aloud, eng, chat = await asyncio.gather(by_prism(told["text"]), by_prism(heard), by_prism(english), chat_grade(told["text"], ideas))
    return [{"passage": passage["id"], "set": told["set"], "lang": told["lang"], "idea": i["text"], "heard": heard, "truth": NAMES[t],
             "prism": own[i["id"]], "prism_heard": aloud[i["id"]], "prism_english": eng[i["id"]], "chat": c}
            for i, t, c in zip(ideas, told["labels"], chat, strict=True) if t]


def score(rows: list[dict], grader: str) -> dict:
    picked = [(r["truth"], r["chat"] if grader == "chat" else judge(r[grader]).label) for r in rows]
    top = [(r["truth"], r["chat"] if grader == "chat" else max(r[grader], key=r[grader].get)) for r in rows]
    said = [(t, p) for t, p in picked if p != "unsure"]
    return {"labels": len(rows), "top_choice_right": sum(t == p for t, p in top), "decided": len(said), "decided_right": sum(t == p for t, p in said),
            "false_contradicted": sum(p == "contradicted" != t for t, p in said), "mistakes": dict(Counter(f"{t} -> {p}" for t, p in said if t != p))}


async def main() -> None:
    data = json.loads((ROOT / "eval" / "labels.json").read_text(encoding="utf-8"))
    gate = asyncio.Semaphore(3)
    rows = [r for group in await asyncio.gather(*(one(p, t, gate) for p in data["passages"] for t in p["retellings"])) for r in group]
    groups = {"all": rows} | {k: [r for r in rows if r["set"] == k] for k in ("first", "fresh")} | {k: [r for r in rows if r["lang"] == k] for k in ("en", "hi", "mix")}
    table = {g: {name: score(some, g) for name, some in groups.items()} for g in ("prism", "prism_heard", "prism_english", "chat")}
    save("grading.json", {"summary": table, "rows": rows})
    for g, by in table.items():
        for name, s in by.items():
            print(f"{g:14} {name:5} top {s['top_choice_right']}/{s['labels']}  decided {s['decided']} right {s['decided_right']}  false contradicted {s['false_contradicted']}  {s['mistakes'] if name in ('all', 'fresh') else ''}")


run(main())
