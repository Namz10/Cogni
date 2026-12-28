"""Bulbul: reads the reader's own recap aloud, and is Axo's voice."""

from __future__ import annotations

import base64
from collections.abc import AsyncIterator
from typing import Any

from pydantic import BaseModel
from sarvamai import AsyncSarvamAI

from app.sarvam.gateway import Caller, Cost, gateway

MAX_CHARS = 300
SAMPLE_RATE = 24_000
V4, V3 = "bulbul:v4-flash", "bulbul:v3"
INR_PER_CHAR = {V4: 2 / 1000, V3: 3 / 1000}
# v4 voices belong to one language each. The installed SDK has none for Malayalam and Odia, so those use v3.
VOICES = {
    "en-IN": (V4, "simran_en_conversation"), "hi-IN": (V4, "ishita_enhi_companion"), "bn-IN": (V4, "roopa_bn_conversational"),
    "gu-IN": (V4, "pooja_gu_conversational"), "kn-IN": (V4, "chaitra_kn_conversation"), "mr-IN": (V4, "ishita_mr_conversational"),
    "pa-IN": (V4, "anand_pa_conversation"), "ta-IN": (V4, "gokul_ta_narration"), "te-IN": (V4, "kavitha_te_conversation"),
    "ml-IN": (V3, "ishita"), "od-IN": (V3, "ishita"),
}


async def speak(caller: Caller, text: str, lang: str, limit: int = MAX_CHARS) -> bytes:
    """MP3 audio. Long text is cut at a word, never refused."""
    text, (model, speaker) = _cut(text, limit), VOICES[lang]

    async def send(client: AsyncSarvamAI, options: dict[str, Any]) -> BaseModel:
        return await client.text_to_speech.convert(text=text, language_code=lang, model=model, speaker=speaker,  # type: ignore[no-any-return]
                                                   output_audio_codec="mp3", request_options=options)  # type: ignore[arg-type]

    inr = len(text) * INR_PER_CHAR[model]
    body = await gateway.call(caller, purpose="speak", product=model, request={"text": text, "lang": lang, "speaker": speaker},
                              reserve=inr, send=send, price=lambda _: Cost(len(text), inr), timeout=30)
    return base64.b64decode("".join(body["audios"]))


async def stream(caller: Caller, text: str, lang: str) -> AsyncIterator[bytes]:
    """Raw 16-bit mono samples at SAMPLE_RATE, as they are made. Speech starts about half a second sooner than with `speak`."""
    text, (model, speaker) = _cut(text), VOICES[lang]

    def send(client: AsyncSarvamAI, options: dict[str, Any]) -> AsyncIterator[bytes]:
        return client.text_to_speech.convert_stream(text=text, language_code=lang, model=model, speaker=speaker,  # type: ignore[no-any-return]
                                                    output_audio_codec="linear16", speech_sample_rate=SAMPLE_RATE, request_options=options)  # type: ignore[arg-type]

    return await gateway.stream(caller, purpose="axo_voice", product=model, send=send, cost=Cost(len(text), len(text) * INR_PER_CHAR[model]), timeout=30)


def _cut(text: str, limit: int = MAX_CHARS) -> str:
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0]
