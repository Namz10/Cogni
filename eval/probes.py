"""Grading of answers to the student (spec 11.3), after a question. Live, under Rs 0.1. Reads eval/probes.json, writes eval/probes_result.json."""

import asyncio
import json
from collections import Counter

from _live import ROOT, run, save

from app.domain.evidence import judge  # noqa: E402
from app.sarvam import prism  # noqa: E402
from app.sarvam.gateway import Caller  # noqa: E402

NAMES = {"k": "recalled_after_cue", "p": "partial", "c": "still_contradicted", "n": "could_not_answer"}


async def one(idea: list[str], case: list[str]) -> dict:
    _, _, asked, said, truth, lang = case
    scores = await prism.judge_probe(Caller(), question=asked, answer=said, idea={"text": idea[0], "quote": idea[1]})
    return {"truth": NAMES[truth], "lang": lang, "answer": said, "top": max(scores, key=scores.__getitem__), "label": judge(scores).label, "scores": scores}


async def main() -> None:
    data = json.loads((ROOT / "eval" / "probes.json").read_text(encoding="utf-8"))
    groups = {}
    for name in ("cases", "fresh"):  # the wording of the question to Prism was chosen on `cases`; `fresh` was only run afterwards
        rows = await asyncio.gather(*(one(data["ideas"][c[0]], c) for c in data[name]))
        groups[name] = report(name, rows)
    save("probes_result.json", groups)


def report(name: str, rows: list[dict]) -> dict:
    decided = [r for r in rows if r["label"] != "unsure"]
    summary = {"cases": len(rows), "top_choice_right": sum(r["top"] == r["truth"] for r in rows), "decided": len(decided), "decided_right": sum(r["label"] == r["truth"] for r in decided),
               "false_contradicted": sum(r["label"] == "still_contradicted" != r["truth"] for r in rows), "mistakes": dict(Counter(f"{r['truth']} -> {r['label']}" for r in decided if r["label"] != r["truth"]))}
    print(name, summary)
    for r in rows:
        if r["label"] != r["truth"]:
            print(f"  {r['truth']} got {r['label']}: {r['answer']} {({k: round(v, 2) for k, v in r['scores'].items()})}")
    return {"summary": summary, "rows": rows}


run(main())
