"""Sarvam Translate: shows an idea in the reader's own language."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel
from sarvamai import AsyncSarvamAI

from app.sarvam.gateway import Caller, Cost, gateway

MODEL = "sarvam-translate:v1"
INR_PER_CHAR = 2 / 1000


async def from_english(caller: Caller, text: str, lang: str) -> str:
    async def send(client: AsyncSarvamAI, options: dict[str, Any]) -> BaseModel:
        return await client.text.translate(input=text, source_language_code="en-IN", target_language_code=lang, model=MODEL,  # type: ignore[no-any-return]
                                           request_options=options)  # type: ignore[arg-type]

    inr = len(text) * INR_PER_CHAR
    body = await gateway.call(caller, purpose="translate_idea", product=MODEL, request={"text": text, "lang": lang}, reserve=inr, send=send,
                              price=lambda _: Cost(len(text), inr), timeout=20)
    return str(body["translated_text"]).strip()
