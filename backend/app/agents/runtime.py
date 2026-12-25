"""A small tool-calling loop shared by the agents.

Tools close over a context the server builds, so a model can never name a user, a session or a record it
was not given. Arguments are validated before a tool runs, and mistakes go back to the model as data.
"""

from __future__ import annotations

import json
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ValidationError

from app.sarvam.gateway import Caller, ToolCall, gateway

C = TypeVar("C")
Outcome = Literal["done", "stopped", "out_of_steps", "out_of_time"]


@dataclass(frozen=True)
class Tool(Generic[C]):
    name: str
    description: str
    args: type[BaseModel]
    run: Callable[[C, Any], Awaitable[dict[str, Any]]]
    ends: bool = False  # a successful call finishes the run; so does any result with "finished": True

    def schema(self) -> dict[str, Any]:
        return {"type": "function", "function": {
            "name": self.name, "description": self.description, "parameters": _inline(self.args.model_json_schema())}}


@dataclass(frozen=True)
class Agent(Generic[C]):
    name: str
    model: str
    tools: tuple[Tool[C], ...]
    max_steps: int = 6
    max_seconds: float = 150
    reasoning_effort: str = "none"
    temperature: float = 0.2
    max_tokens: int = 4000


@dataclass
class Trace:
    """What happened, in counts and reasons. Never page text or a reader's words."""

    steps: list[tuple[str, int, str | None, str]] = field(default_factory=list)

    def add(self, agent: str, step: int, tool: str | None, summary: str) -> None:
        self.steps.append((agent, step, tool, summary[:300]))


async def run_agent(agent: Agent[C], ctx: C, caller: Caller, messages: list[dict[str, Any]], trace: Trace) -> Outcome:
    """Run until a finishing tool succeeds, the model stops calling tools, or a limit is reached.

    Results live in ctx, so the caller keeps whatever was accepted however the run ends.
    """
    tools = {t.name: t for t in agent.tools}
    schemas = [t.schema() for t in agent.tools]
    history = list(messages)
    started = time.monotonic()
    for step in range(1, agent.max_steps + 1):
        if time.monotonic() - started > agent.max_seconds:
            trace.add(agent.name, step, None, "stopped: out of time")
            return "out_of_time"
        reply = await gateway.chat(caller, purpose=agent.name, model=agent.model, messages=history, tools=schemas, tool_choice="auto",
                                   reasoning_effort=agent.reasoning_effort, temperature=agent.temperature, max_tokens=agent.max_tokens)
        if not reply.tool_calls:
            trace.add(agent.name, step, None, f"no tool called, finish={reply.finish_reason}")
            return "stopped"
        history.append({"role": "assistant", "content": reply.content, "tool_calls": [
            {"id": c.id, "type": "function", "function": {"name": c.name, "arguments": c.arguments}} for c in reply.tool_calls]})
        done = False
        for call in reply.tool_calls:  # Sarvam may send several at once, and each needs an answer
            result = await _run_tool(tools.get(call.name), call, ctx)
            trace.add(agent.name, step, call.name if call.name in tools else "unknown", str(result.get("summary") or result.get("error") or "ok"))
            history.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
            done = done or (call.name in tools and tools[call.name].ends and "error" not in result) or result.get("finished") is True
        if done:
            return "done"
    trace.add(agent.name, agent.max_steps, None, "stopped: out of steps")
    return "out_of_steps"


async def _run_tool(tool: Tool[C] | None, call: ToolCall, ctx: C) -> dict[str, Any]:
    if tool is None:
        return {"error": "no such tool"}
    try:
        args = tool.args.model_validate_json(call.arguments or "{}")
    except ValidationError as e:
        problems = [f"{'.'.join(map(str, p['loc']))}: {p['msg']}" for p in e.errors()[:5]]
        return {"error": "invalid arguments: " + "; ".join(problems)}
    return await tool.run(ctx, args)


def _inline(schema: dict[str, Any]) -> dict[str, Any]:
    """Replace $ref with the definition itself, and drop titles the model doesn't need."""
    definitions = schema.get("$defs", {})

    def walk(node: Any, names: bool = False) -> Any:
        if isinstance(node, list):
            return [walk(n) for n in node]
        if not isinstance(node, dict):
            return node
        if "$ref" in node:
            return walk(definitions[node["$ref"].rsplit("/", 1)[1]])
        # Inside "properties" the keys are field names, so a field called "title" must survive.
        return {k: walk(v, k == "properties") for k, v in node.items() if names or k not in ("$defs", "title")}

    return dict(walk(schema))
