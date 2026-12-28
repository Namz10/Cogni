"""EmbeddingGemma on Sarvam's Token Factory: finds the passage a question is about, even when they are in different languages."""

from __future__ import annotations

import asyncio
import math
from array import array
from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError

from app.sarvam.gateway import Caller, Cost, gateway

MODEL = "embeddinggemma-2"
SIZE = 768
INR_PER_TOKEN = 2 / 1e6
BATCH = 32
_PREFIX = {"passage": "title: none | text: ", "question": "task: search result | query: "}  # the model was trained with these


class _Reply(BaseModel):
    data: list[dict[str, Any]]
    usage: dict[str, Any] | None = None


async def embed(caller: Caller, texts: Sequence[str], kind: str) -> list[array[float]]:
    batches = [texts[i:i + BATCH] for i in range(0, len(texts), BATCH)]
    return [v for group in await asyncio.gather(*(_embed(caller, b, kind) for b in batches)) for v in group]


async def _embed(caller: Caller, texts: Sequence[str], kind: str) -> list[array[float]]:
    request = {"model": MODEL, "input": [_PREFIX[kind] + t for t in texts]}

    async def send(client: AsyncSarvamAI, options: dict[str, Any]) -> BaseModel:
        # The SDK has no method for this yet, so its own signed-in connection is used directly.
        wrapper = client._client_wrapper
        r = await wrapper.httpx_client.request("v2/embeddings", base_url=wrapper.get_environment().base, method="POST", json=request, request_options=options)  # type: ignore[arg-type]
        if r.status_code != 200:
            raise ApiError(status_code=r.status_code, headers=dict(r.headers), body=r.text[:300])
        return _Reply.model_validate(r.json())

    reserve = sum(map(len, request["input"])) * INR_PER_TOKEN
    body = await gateway.call(caller, purpose=f"find_{kind}", product=MODEL, request=request, reserve=reserve, send=send, timeout=20,
                              price=lambda b: Cost((b["usage"] or {}).get("total_tokens", 0), ((b["usage"] or {}).get("total_tokens") or 0) * INR_PER_TOKEN))
    return [array("f", d["embedding"]) for d in sorted(body["data"], key=lambda d: d["index"])]


def pack(vectors: Sequence[array[float]]) -> bytes:
    return b"".join(v.tobytes() for v in vectors)


def unpack(data: bytes) -> list[array[float]]:
    step = SIZE * 4
    return [array("f", data[i:i + step]) for i in range(0, len(data), step)]


def likeness(a: array[float], b: array[float]) -> float:
    return math.sumprod(a, b) / (math.sqrt(math.sumprod(a, a) * math.sumprod(b, b)) or 1.0)
