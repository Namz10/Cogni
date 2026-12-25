"""Spike 5: sarvam-105b-conversations live turn latency and structured JSON.

Turns use a forced tool call. The probe at the end records why: strict json_schema can emit endless
whitespace until max_tokens when the prompt does not also describe the JSON.
"""

import json
import statistics
from concurrent.futures import ThreadPoolExecutor

from _common import client, save, timed

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["question", "understanding", "done"], "properties": {
    "question": {"type": "string"}, "understanding": {"type": "string"}, "done": {"type": "boolean"}}}
SYSTEM = ("You are a curious student who has NOT read the book. Use only what the reader says; never add facts from outside. "
          "Ask one short question and say back what you understood so far.")
TURNS = [
    "Marcus कहता है कि सुबह उठकर खुद को बोलो कि आज rude लोग मिलेंगे, but they can't really hurt me.",
    "क्योंकि वो लोग good और evil का फर्क नहीं जानते, it's ignorance.",
    "Like हाथ और पैर साथ काम करते हैं, वैसे ही हम cooperation के लिए बने हैं.",
]


TOOL = {"tools": [{"type": "function", "function": {"name": "ask", "description": "Take your turn", "parameters": SCHEMA}}],
        "tool_choice": {"type": "function", "function": {"name": "ask"}}}
STRICT = {"response_format": {"type": "json_schema", "json_schema": {"name": "student_turn", "strict": True, "schema": SCHEMA}}}


def valid(body: str | None) -> bool:
    try:
        return set(json.loads(body or "")) == set(SCHEMA["required"])
    except ValueError:
        return False


def main() -> None:
    c = client()
    tokens = [0, 0]

    def call(messages, mode):
        r, ms = timed(lambda: c.chat.completions_v2(
            model="sarvam-105b-conversations", messages=messages, temperature=0.4, max_tokens=300, **mode))
        tokens[0] += r.usage.prompt_tokens
        tokens[1] += r.usage.completion_tokens
        m = r.choices[0].message
        return (m.tool_calls[0].function.arguments if m.tool_calls else m.content), r.choices[0].finish_reason, ms

    messages, turns = [{"role": "system", "content": SYSTEM}], []
    for said in TURNS:
        messages.append({"role": "user", "content": said})
        body, finish, ms = call(messages, TOOL)
        turns.append({"ms": ms, "finish": finish, "valid": valid(body), "reply": body})
        messages.append({"role": "assistant", "content": body or ""})

    def probe(i: int, mode) -> bool:
        return valid(call([{"role": "system", "content": SYSTEM}, {"role": "user", "content": TURNS[i % 3]}], mode)[0])

    with ThreadPoolExecutor(6) as pool:
        strict = list(pool.map(lambda i: probe(i, STRICT), range(12)))
        tool = list(pool.map(lambda i: probe(i, TOOL), range(12)))
    save("conversations", {
        "valid_schema": all(t["valid"] for t in turns),
        "forced_tool_reliable": all(tool),
    }, {"median_ms": statistics.median(t["ms"] for t in turns), "turns": turns,
        "valid_forced_tool": f"{sum(tool)}/12", "valid_strict_json_schema": f"{sum(strict)}/12",
        "est_inr": round((tokens[0] * 10 + tokens[1] * 25) / 1e6, 5)})


if __name__ == "__main__":
    main()
