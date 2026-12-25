"""Saaras: speech to text that keeps English in Latin script and Indian languages in their own."""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel
from sarvamai import AsyncSarvamAI

from app.sarvam.gateway import Caller, Cost, gateway

MODEL = "saaras:v4"
INR_PER_SECOND = 0.49 / 60
MAX_SECONDS = 30  # Sarvam's limit for one request
MAX_TERMS, MAX_TERM_LENGTH = 50, 64
_WAV_BYTES_PER_SECOND = 32_000  # 16 kHz, 16-bit, mono: the format our recorder sends


@dataclass(frozen=True)
class Heard:
    text: str
    lang: str | None


async def transcribe(caller: Caller, audio: bytes, kind: str, keyterms: Sequence[str] = ()) -> Heard:
    """One clip of up to 30 seconds. The language is always detected, because readers switch mid-sentence."""
    # Other formats don't reveal their length cheaply, so they are counted as a full clip.
    seconds = min(MAX_SECONDS, len(audio) / _WAV_BYTES_PER_SECOND) if kind == "wav" else MAX_SECONDS
    terms = [t for t in keyterms if len(t) <= MAX_TERM_LENGTH][:MAX_TERMS]
    extra: dict[str, Any] = {"keyterms": terms} if terms else {}

    async def send(client: AsyncSarvamAI, options: dict[str, Any]) -> BaseModel:
        return await client.speech_to_text.transcribe(  # type: ignore[no-any-return]
            file=(f"audio.{kind}", audio, f"audio/{'mpeg' if kind == 'mp3' else kind}"), model=MODEL, mode="codemix",
            language_code="unknown", request_options=options, **extra)  # type: ignore[arg-type]

    inr = seconds * INR_PER_SECOND
    body = await gateway.call(caller, purpose="transcribe", product=MODEL, request={"sha256": hashlib.sha256(audio).hexdigest(), "keyterms": terms},
                              reserve=inr, send=send, price=lambda _: Cost(seconds, inr), timeout=45)
    return Heard((body.get("transcript") or "").strip(), body.get("language_code"))
