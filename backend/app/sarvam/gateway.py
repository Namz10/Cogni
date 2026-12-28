"""The only door to Sarvam. Every call is capped in Postgres first, retried politely and logged to api_calls.

Spend is reserved before the network call and corrected afterwards. The reservation runs under a lock, so
parallel requests cannot all pass the check and then overspend together. No transaction is open while waiting.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import random
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, ValidationError
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError

from app.config import get_settings
from app.db.pool import get_pool
from app.errors import AppError

log = logging.getLogger("cogni.sarvam")

RETRY_STATUSES = frozenset({429, 502, 503})
MAX_ATTEMPTS = 3
MAX_IN_FLIGHT = 8  # the rest wait here, not in the queue for our 3 database connections, which times out
CASSETTES = Path(__file__).resolve().parents[2] / "tests" / "cassettes" / "live"  # gitignored

# Published pay-as-you-go prices, 25 Dec 2026. The 105B prices are introductory until 31 Dec 2026.
INR_CHAT = {"gemma4": (35 / 1e6, 90 / 1e6)}  # Token Factory
INR_CHAT_IN, INR_CHAT_OUT = 10 / 1e6, 25 / 1e6  # Sarvam's own models
INR_PRISM_IN = 4 / 1e6


@dataclass(frozen=True)
class Caller:
    """Who a call is billed to. user_id None is for our own scripts and counts only towards the global cap."""

    user_id: str | None = None
    is_demo: bool = False
    session_id: str | None = None


@dataclass(frozen=True)
class Cost:
    units: float
    inr: float


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str


@dataclass(frozen=True)
class ChatReply:
    content: str
    tool_calls: list[ToolCall]
    finish_reason: str | None


Send = Callable[[AsyncSarvamAI, dict[str, Any]], Awaitable[BaseModel]]


class Gateway:
    def __init__(self, client: AsyncSarvamAI | None = None, sleep: Callable[[float], Awaitable[None]] = asyncio.sleep) -> None:
        self._client = client
        self._sleep = sleep
        self._slots = asyncio.Semaphore(MAX_IN_FLIGHT)

    def _sarvam(self) -> AsyncSarvamAI:
        if self._client is None:
            key = get_settings().sarvam_api_key
            if not key:
                raise AppError(503, "ai_not_configured", "AI checks are off. Logging still works.")
            self._client = AsyncSarvamAI(api_subscription_key=key)
        return self._client

    async def call(self, caller: Caller, *, purpose: str, product: str, request: dict[str, Any], reserve: float,
                   send: Send, price: Callable[[dict[str, Any]], Cost], timeout: float = 60) -> dict[str, Any]:
        """Run one Sarvam request. `request` identifies it for cassettes, and must not hold raw bytes."""
        mode = get_settings().cassette
        tape = CASSETTES / (hashlib.sha256(json.dumps([product, request], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:32] + ".json")
        if mode == "replay":
            if not tape.exists():
                raise AppError(503, "cassette_missing", f"No recording for {purpose}.")
            return dict(json.loads(tape.read_text(encoding="utf-8")))

        async with self._slots:
            body = await self._send(caller, purpose, product, reserve, send, price, timeout)
        if mode == "record":
            tape.parent.mkdir(parents=True, exist_ok=True)
            tape.write_text(json.dumps(body, ensure_ascii=False, indent=1), encoding="utf-8")
        return body

    async def _send(self, caller: Caller, purpose: str, product: str, reserve: float, send: Send,
                    price: Callable[[dict[str, Any]], Cost], timeout: float) -> dict[str, Any]:
        async def run(client: AsyncSarvamAI, options: dict[str, Any]) -> dict[str, Any]:
            return (await send(client, options)).model_dump(mode="json")

        call_id, started, body = await self._attempt(caller, purpose, product, reserve, run, timeout)
        await self._finish(call_id, started, 200, price(body))
        return body

    async def stream(self, caller: Caller, *, purpose: str, product: str, cost: Cost, timeout: float,
                     send: Callable[[AsyncSarvamAI, dict[str, Any]], AsyncIterator[bytes]]) -> AsyncIterator[bytes]:
        """Pass a reply on as it arrives. Waits for the first piece, so a failure is still an ordinary error. Never recorded to a cassette."""
        if get_settings().cassette == "replay":
            raise AppError(503, "cassette_missing", f"No recording for {purpose}.")

        async def run(client: AsyncSarvamAI, options: dict[str, Any]) -> tuple[bytes, AsyncIterator[bytes]]:
            pieces = send(client, options)
            return await anext(pieces, b""), pieces

        # Not under `_slots`: listening lasts as long as the reader's connection, and must not hold up other work.
        call_id, started, (first, rest) = await self._attempt(caller, purpose, product, cost.inr, run, timeout)
        await self._finish(call_id, started, 200, cost)  # known in advance, and still owed if the reader stops listening

        async def pieces() -> AsyncIterator[bytes]:
            yield first
            try:
                async for piece in rest:
                    yield piece
            except (ApiError, httpx.HTTPError) as e:
                log.warning("sarvam %s stopped early: %s", purpose, type(e).__name__)  # the words are on screen anyway
        return pieces()

    async def _attempt[T](self, caller: Caller, purpose: str, product: str, reserve: float,
                          run: Callable[[AsyncSarvamAI, dict[str, Any]], Awaitable[T]], timeout: float) -> tuple[int, float, T]:
        """Reserve the cost, then send, politely trying again. A failure is logged and raised as our own error."""
        client = self._sarvam()
        call_id = await self._reserve(caller, purpose, product, reserve)
        # The SDK retries by default, including statuses we must not repeat, so turn that off.
        options = {"timeout_in_seconds": timeout, "max_retries": 0}
        started = time.perf_counter()
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                return call_id, started, await run(client, options)
            except ApiError as e:
                status = e.status_code or 0
                if status in RETRY_STATUSES and attempt < MAX_ATTEMPTS:
                    await self._sleep(2 ** (attempt - 1) * (0.5 + random.random() / 2))
                    continue
                await self._finish(call_id, started, status, Cost(0, 0))
                log.warning("sarvam %s failed: status %s after %s attempt(s)", purpose, status, attempt)
                raise _translate(status) from None
            except httpx.HTTPError as e:
                # We can't tell whether Sarvam did the work, so the reserved amount stays counted.
                await self._finish(call_id, started, 0, None)
                log.warning("sarvam %s failed: %s", purpose, type(e).__name__)
                raise AppError(503, "ai_unreachable", "The AI service didn't answer. Try again.", True) from None
            except ValidationError:
                # The SDK refuses replies that don't match its types. We were probably charged, so keep the reservation.
                await self._finish(call_id, started, 200, None)
                log.warning("sarvam %s: reply did not match the SDK's types", purpose)
                raise AppError(502, "ai_bad_reply", "The AI service sent something we couldn't read.") from None
        raise AssertionError("unreachable")

    async def _reserve(self, caller: Caller, purpose: str, product: str, inr: float) -> int:
        s = get_settings()
        user_cap = s.demo_user_cap_inr if caller.is_demo else s.daily_user_cap_inr
        pool = await get_pool()
        async with pool.connection() as conn:
            await conn.execute("SELECT pg_advisory_xact_lock(hashtext('cogni_spend'))")
            row = await (await conn.execute(
                """SELECT COALESCE(SUM(est_inr), 0) AS everyone,
                          COALESCE(SUM(est_inr) FILTER (WHERE user_id = %s), 0) AS mine
                   FROM api_calls WHERE created_at > now() - INTERVAL '24 hours'""", (caller.user_id,))).fetchone()
            assert row is not None
            if row["everyone"] + inr > s.global_daily_cap_inr:
                raise AppError(402, "global_cap_reached", "AI checks are paused for today. Logging still works.")
            if caller.user_id is not None and row["mine"] + inr > user_cap:
                raise AppError(402, "user_cap_reached", "You've used today's AI checks. Logging still works.")
            made = await (await conn.execute(
                """INSERT INTO api_calls (user_id, session_id, purpose, product, est_inr)
                   VALUES (%s, %s, %s, %s, %s) RETURNING id""",
                (caller.user_id, caller.session_id, purpose, product, inr))).fetchone()
            assert made is not None
            return int(made["id"])

    async def _finish(self, call_id: int, started: float, status: int, cost: Cost | None) -> None:
        latency = round((time.perf_counter() - started) * 1000)  # before waiting for a database connection
        pool = await get_pool()
        async with pool.connection() as conn:
            await conn.execute(
                "UPDATE api_calls SET status = %s, latency_ms = %s, units = %s, est_inr = COALESCE(%s, est_inr) WHERE id = %s",
                (status, latency, cost.units if cost else None, cost.inr if cost else None, call_id))

    async def chat(self, caller: Caller, *, purpose: str, messages: list[dict[str, Any]], model: str = "sarvam-105b",
                   reasoning_effort: str = "none", temperature: float = 0.2, max_tokens: int = 2000,
                   tools: list[dict[str, Any]] | None = None, tool_choice: Any = None, timeout: float = 90) -> ChatReply:
        request: dict[str, Any] = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
        if model.startswith("sarvam"):
            request["reasoning_effort"] = reasoning_effort  # the others think only when asked to
        inr_in, inr_out = INR_CHAT.get(model, (INR_CHAT_IN, INR_CHAT_OUT))
        if tools:
            request["tools"] = tools
        if tool_choice:
            request["tool_choice"] = tool_choice
        # Upper bound: no script here averages under one character per token.
        size = len(json.dumps([messages, tools], ensure_ascii=False))

        async def send(client: AsyncSarvamAI, options: dict[str, Any]) -> BaseModel:
            return await client.chat.completions_v2(**request, request_options=options)  # type: ignore[no-any-return, arg-type]

        def price(body: dict[str, Any]) -> Cost:
            u = body["usage"]
            return Cost(u["total_tokens"], u["prompt_tokens"] * inr_in + u["completion_tokens"] * inr_out)

        body = await self.call(caller, purpose=purpose, product=model, request=request, send=send, price=price,
                               reserve=size * inr_in + max_tokens * inr_out, timeout=timeout)
        choice = body["choices"][0]
        message = choice["message"]
        calls = [ToolCall(c["id"], c["function"]["name"], c["function"]["arguments"]) for c in message.get("tool_calls") or []]
        return ChatReply((message.get("content") or "").strip(), calls, choice.get("finish_reason"))


def _translate(status: int) -> AppError:
    if status == 402:
        return AppError(402, "ai_credits_exhausted", "AI checks are paused. Logging still works.")
    if status == 429:
        return AppError(503, "ai_busy", "The AI service is busy. Try again in a moment.", True)
    if status >= 500 or status == 0:
        return AppError(503, "ai_unreachable", "The AI service didn't answer. Try again.", True)
    return AppError(502, "ai_rejected", "The AI service couldn't process that.")


gateway = Gateway()
