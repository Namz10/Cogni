from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, File, Path, UploadFile
from fastapi.responses import StreamingResponse

from app.api.deps import Reader
from app.api.schemas import Spoken, Talk, TalkIn, TalkLine, TalkTurn, TalkTurnIn
from app.errors import AppError
from app.sarvam.tts import SAMPLE_RATE
from app.services import talks, uploads

router = APIRouter(prefix="/talks")


@router.post("", status_code=201, response_model=Talk)
async def start(body: TalkIn, user: Reader) -> dict[str, Any]:
    return await talks.start(user, body.title, body.book_id)


@router.get("", response_model=list[TalkLine])
async def everything(user: Reader) -> list[dict[str, Any]]:
    return await talks.everything(user)


@router.get("/{talk_id}", response_model=Talk)
async def one(talk_id: str, user: Reader) -> dict[str, Any]:
    return await talks.one(user, talk_id)


@router.delete("/{talk_id}", status_code=204)
async def forget(talk_id: str, user: Reader) -> None:
    await talks.forget(user, talk_id)


@router.post("/{talk_id}/hear", response_model=Spoken)
async def hear(talk_id: str, user: Reader, file: Annotated[UploadFile, File()]) -> dict[str, Any]:
    """Words for up to 30 seconds of speech. The sound is not stored."""
    if (file.size or 0) > uploads.MAX_TOTAL_BYTES:
        raise AppError(413, "upload_too_large", "That was too long to hear in one go.")
    return await talks.hear(user, talk_id, await file.read())


@router.post("/{talk_id}/turns", response_model=TalkTurn)
async def say(talk_id: str, body: TalkTurnIn, user: Reader) -> dict[str, Any]:
    return await talks.say(user, talk_id, body.n, body.text)


@router.get("/{talk_id}/turns/{n}/audio")
async def voice(talk_id: str, n: Annotated[int, Path(ge=0)], user: Reader) -> StreamingResponse:
    """Raw 16-bit mono sound, played as it arrives. iPhones won't play a streamed MP3 from an address like this one."""
    return StreamingResponse(await talks.voice(user, talk_id, n), media_type="application/octet-stream",
                             headers={"X-Sample-Rate": str(SAMPLE_RATE), "Cache-Control": "private, max-age=86400", "X-Accel-Buffering": "no"})
