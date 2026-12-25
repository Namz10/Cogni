"""Spike 4: sarvam-105b reasoning_effort, tool calling and parallel tool calls.

Uses reasoning_effort="none" for the tool loop and records how often "low" fails to call a tool at all.
"""

import json
from concurrent.futures import ThreadPoolExecutor

from _common import PASSAGES, attempt, client, save

TOOLS = [
    {"type": "function", "function": {
        "name": "propose_ideas", "description": "Submit ideas found on the page, each with an exact quote.",
        "parameters": {"type": "object", "properties": {"ideas": {"type": "array", "items": {
            "type": "object",
            "properties": {"text": {"type": "string"}, "quote": {"type": "string"}, "page": {"type": "integer"}},
            "required": ["text", "quote", "page"]}}}, "required": ["ideas"]}}},
    {"type": "function", "function": {
        "name": "get_book_terms", "description": "Get the names and terms already known for this book.",
        "parameters": {"type": "object", "properties": {}}}},
]


def main() -> None:
    c = client(180)
    page = (PASSAGES / "01_meditations_en.txt").read_text(encoding="utf-8")
    msgs = [
        {"role": "system", "content": "You extract ideas from book pages. In your FIRST reply call BOTH tools: get_book_terms and propose_ideas."},
        {"role": "user", "content": f'<page number="41">\n{page}\n</page>\nPropose 3 ideas. Copy each quote exactly, 5 to 25 words.'},
    ]
    usage_in = usage_out = 0

    def summary(r, ms, err):
        nonlocal usage_in, usage_out
        if err:
            return {"error": err, "ms": ms}
        m, u = r.choices[0].message, r.usage
        usage_in += u.prompt_tokens
        usage_out += u.completion_tokens
        return {"ms": ms, "finish": r.choices[0].finish_reason, "tokens_in": u.prompt_tokens, "tokens_out": u.completion_tokens,
                "reasoning_chars": len(getattr(m, "reasoning_content", None) or ""), "content": (m.content or "")[:200],
                "tool_calls": [t.function.name for t in (m.tool_calls or [])]}

    tool_r, ms, err = attempt(lambda: c.chat.completions_v2(
        model="sarvam-105b", messages=msgs, tools=TOOLS, tool_choice="auto",
        reasoning_effort="none", temperature=0.2, max_tokens=3000))
    tools = summary(tool_r, ms, err)

    ideas, follow = [], {"error": "skipped"}
    if tool_r and tool_r.choices[0].message.tool_calls:
        calls = tool_r.choices[0].message.tool_calls
        for t in calls:
            if t.function.name == "propose_ideas":
                ideas = json.loads(t.function.arguments)["ideas"]
        history = msgs + [
            {"role": "assistant", "content": tool_r.choices[0].message.content or "", "tool_calls": [
                {"id": t.id, "type": "function", "function": {"name": t.function.name, "arguments": t.function.arguments}} for t in calls]},
            *[{"role": "tool", "tool_call_id": t.id, "content": '{"ok": true}'} for t in calls]]
        follow = summary(*attempt(lambda: c.chat.completions_v2(
            model="sarvam-105b", messages=history, tools=TOOLS, reasoning_effort="none", temperature=0.2, max_tokens=1500)))

    ping = [{"role": "user", "content": "Reply with the single word: ready"}]
    efforts = {str(e): summary(*attempt(lambda e=e: c.chat.completions_v2(
        model="sarvam-105b", messages=ping, reasoning_effort=e, max_tokens=300))) for e in ("low", "none", None)}
    with ThreadPoolExecutor(4) as pool:
        low = [summary(*r) for r in pool.map(lambda _: attempt(lambda: c.chat.completions_v2(
            model="sarvam-105b", messages=msgs, tools=TOOLS, reasoning_effort="low", temperature=0.2, max_tokens=4000)), range(4))]
        none = [summary(*r) for r in pool.map(lambda _: attempt(lambda: c.chat.completions_v2(
            model="sarvam-105b", messages=msgs, tools=TOOLS, reasoning_effort="none", temperature=0.2, max_tokens=4000)), range(4))]
    flat = " ".join(page.split())
    exact = sum(" ".join(i["quote"].split()).rstrip(".") in flat for i in ideas)
    save("chat", {
        "tool_call_made": bool(tools.get("tool_calls")),
        "ideas_returned": len(ideas) > 0,
        "tool_result_round_trip": "error" not in follow,
        "low_effort_answers": "ready" in efforts["low"].get("content", "").lower(),
    }, {"parallel_tool_calls_seen": len(tools.get("tool_calls") or []) > 1, "tools": tools, "ideas": ideas,
        "exact_quotes": f"{exact}/{len(ideas)}", "after_tool_results": follow, "reasoning_effort": efforts,
        "called_a_tool": {"low": f"{sum(bool(r.get('tool_calls')) for r in low)}/4", "none": f"{sum(bool(r.get('tool_calls')) for r in none)}/4"},
        "ms": {"low": [r["ms"] for r in low], "none": [r["ms"] for r in none]},
        "est_inr": round((usage_in * 10 + usage_out * 25) / 1e6, 5)})


if __name__ == "__main__":
    main()
