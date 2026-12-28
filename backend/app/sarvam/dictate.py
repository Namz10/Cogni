"""Dictate: speech to a finished sentence. A spoken doubt is full of "um, that line, no, the one before", and this leaves it out."""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel
from sarvamai import AsyncSarvamAI

from app.sarvam.gateway import Caller, Cost, gateway

PRODUCT = "dictate"
INR_PER_SECOND = 0.50 / 60
MAX_SECONDS = 30
MAX_TERMS = 40
_WAV_BYTES_PER_SECOND = 32_000  # 16 kHz, 16-bit, mono: the format our recorder sends


async def write_down(caller: Caller, audio: bytes, kind: str, names: Sequence[str] = ()) -> str:
    """One clip of up to 30 seconds, in the languages it was spoken in. `names` are spellings from the book."""
    seconds = min(MAX_SECONDS, len(audio) / _WAV_BYTES_PER_SECOND) if kind == "wav" else MAX_SECONDS
    terms = [n for n in names if len(n) <= 64][:MAX_TERMS]
    extra: dict[str, Any] = {"vocabulary": [{"word": t} for t in terms]} if terms else {}

    async def send(client: AsyncSarvamAI, options: dict[str, Any]) -> BaseModel:
        return await client.dictate.transcribe(file=(f"audio.{kind}", audio, f"audio/{'mpeg' if kind == 'mp3' else kind}"), mode="codemix",
                                               request_options=options, **extra)  # type: ignore[arg-type]

    inr = seconds * INR_PER_SECOND
    body = await gateway.call(caller, purpose="write_down_doubt", product=PRODUCT, request={"sha256": hashlib.sha256(audio).hexdigest(), "terms": terms},
                              reserve=inr, send=send, price=lambda _: Cost(seconds, inr), timeout=45)
    return str(body.get("text") or body.get("transcript") or "").strip()
