"""Bulbul: reads the student's questions and the reader's own recap aloud."""

from __future__ import annotations

import base64
from typing import Any

from pydantic import BaseModel
from sarvamai import AsyncSarvamAI

from app.sarvam.gateway import Caller, Cost, gateway

MAX_CHARS = 300
V4, V3 = "bulbul:v4-flash", "bulbul:v3"
INR_PER_CHAR = {V4: 2 / 1000, V3: 3 / 1000}
# v4 voices belong to one language each. The installed SDK has none for Malayalam and Odia, so those use v3.
VOICES = {
    "en-IN": (V4, "simran_en_conversation"), "hi-IN": (V4, "ishita_enhi_companion"), "bn-IN": (V4, "roopa_bn_conversational"),
    "gu-IN": (V4, "pooja_gu_conversational"), "kn-IN": (V4, "chaitra_kn_conversation"), "mr-IN": (V4, "ishita_mr_conversational"),
    "pa-IN": (V4, "anand_pa_conversation"), "ta-IN": (V4, "gokul_ta_narration"), "te-IN": (V4, "kavitha_te_conversation"),
    "ml-IN": (V3, "ishita"), "od-IN": (V3, "ishita"),
}


async def speak(caller: Caller, text: str, lang: str) -> bytes:
    """MP3 audio. Long text is cut at a word, never refused."""
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS].rsplit(" ", 1)[0]
    model, speaker = VOICES[lang]

    async def send(client: AsyncSarvamAI, options: dict[str, Any]) -> BaseModel:
        return await client.text_to_speech.convert(text=text, language_code=lang, model=model, speaker=speaker,  # type: ignore[no-any-return]
                                                   output_audio_codec="mp3", request_options=options)  # type: ignore[arg-type]

    inr = len(text) * INR_PER_CHAR[model]
    body = await gateway.call(caller, purpose="speak", product=model, request={"text": text, "lang": lang, "speaker": speaker},
                              reserve=inr, send=send, price=lambda _: Cost(len(text), inr), timeout=30)
    return base64.b64decode("".join(body["audios"]))
