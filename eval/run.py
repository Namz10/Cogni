"""Grading eval (spec 17.1), first version: typed retellings, so it measures grading alone. Live, under Rs 1.

Compares three graders on the same labels: Prism on the reader's own words, Prism on an English version of them, and
sarvam-105b choosing a label. Thresholds are the app's current ones; nothing is tuned here. Writes eval/grading.json.
"""

import asyncio
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.db.pool import close_pool  # noqa: E402
from app.domain.evidence import judge  # noqa: E402
from app.sarvam import prism  # noqa: E402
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


async def one(passage: dict, told: dict) -> list[dict]:
    ideas = [{"id": str(n), "text": t, "quote": q} for n, (t, q) in enumerate(passage["ideas"])]

    async def by_prism(text: str) -> dict:
        return await prism.judge_ideas(ME, book_title=passage["title"], lens="absorb", retelling=text, ideas=ideas)

    english = told["text"] if told["lang"] == "en" else await to_english(told["text"])
    own, eng, chat = await asyncio.gather(by_prism(told["text"]), by_prism(english), chat_grade(told["text"], ideas))
    return [{"passage": passage["id"], "lang": told["lang"], "idea": i["text"], "truth": NAMES[t], "prism": own[i["id"]], "prism_english": eng[i["id"]], "chat": c}
            for i, t, c in zip(ideas, told["labels"], chat, strict=True) if t]


def score(rows: list[dict], grader: str) -> dict:
    picked = [(r["truth"], r["chat"] if grader == "chat" else judge(r[grader]).label) for r in rows]
    top = [(r["truth"], r["chat"] if grader == "chat" else max(r[grader], key=r[grader].get)) for r in rows]
    said = [(t, p) for t, p in picked if p != "unsure"]
    return {"labels": len(rows), "top_choice_right": sum(t == p for t, p in top), "decided": len(said), "decided_right": sum(t == p for t, p in said),
            "false_contradicted": sum(p == "contradicted" != t for t, p in said), "mistakes": dict(Counter(f"{t} -> {p}" for t, p in said if t != p))}


async def main() -> None:
    data = json.loads((ROOT / "eval" / "labels.json").read_text(encoding="utf-8"))
    rows = [r for group in await asyncio.gather(*(one(p, t) for p in data["passages"] for t in p["retellings"])) for r in group]
    await close_pool()
    table = {g: {"all": score(rows, g)} | {lang: score([r for r in rows if r["lang"] == lang], g) for lang in ("en", "hi", "mix")} for g in ("prism", "prism_english", "chat")}
    (ROOT / "eval" / "grading.json").write_text(json.dumps({"summary": table, "rows": rows}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for g, by in table.items():
        for lang, s in by.items():
            print(f"{g:14} {lang:4} top {s['top_choice_right']}/{s['labels']}  decided {s['decided']} right {s['decided_right']}  false contradicted {s['false_contradicted']}  {s['mistakes'] if lang == 'all' else ''}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
