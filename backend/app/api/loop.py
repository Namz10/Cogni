from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, File, Form, Query, Response, UploadFile

from app.api.deps import Reader
from app.api.schemas import AnswerIn, Heard, OverrideIn, Report, RetellIn, SealIn, SessionStatus, TraceOut, TranscriptIn
from app.errors import AppError
from app.services import capture, loop, uploads

router = APIRouter()
Audio = Annotated[UploadFile, File()]


async def _read(file: UploadFile) -> bytes:
    if (file.size or 0) > uploads.MAX_TOTAL_BYTES:
        raise AppError(413, "upload_too_large", "That recording is too long. Send shorter pieces.")
    return await file.read()


def _mp3(data: bytes) -> Response:
    # The words behind one address never change, so the browser may keep it and we pay for it once.
    return Response(data, media_type="audio/mpeg", headers={"Cache-Control": "private, max-age=86400"})


@router.post("/sessions/{session_id}/audio", status_code=204)
async def add_audio(session_id: str, user: Reader, file: Audio, seq: Annotated[int, Query(ge=0, lt=loop.MAX_CHUNKS)]) -> None:
    """One piece of the retelling, up to 30 seconds. Sending the same number again replaces it."""
    await capture.sweep()
    await loop.add_audio(user, session_id, seq, await _read(file))


@router.post("/sessions/{session_id}/retell", response_model=SessionStatus)
async def retell(session_id: str, body: RetellIn, user: Reader) -> dict[str, Any]:
    """The reader is done. Returns at once; poll `status` for the rest."""
    return await loop.finish_retelling(user, session_id, body.text, body.chunks)


@router.patch("/sessions/{session_id}/transcript", response_model=SessionStatus)
async def fix_transcript(session_id: str, body: TranscriptIn, user: Reader) -> dict[str, Any]:
    return await loop.fix_transcript(user, session_id, body.text)


@router.get("/sessions/{session_id}/report", response_model=Report)
async def report(session_id: str, user: Reader) -> dict[str, Any]:
    return await loop.report(user, session_id)


@router.post("/sessions/{session_id}/answers", response_model=SessionStatus)
async def answer(session_id: str, body: AnswerIn, user: Reader) -> dict[str, Any]:
    return await loop.answer(user, session_id, body.turn, body.text, body.input)


@router.post("/sessions/{session_id}/student/stop", response_model=SessionStatus)
async def stop_student(session_id: str, user: Reader) -> dict[str, Any]:
    return await loop.stop_student(user, session_id)


@router.get("/sessions/{session_id}/questions/{turn}/audio")
async def question_audio(session_id: str, turn: int, user: Reader) -> Response:
    return _mp3(await loop.question_audio(user, session_id, turn))


@router.get("/sessions/{session_id}/recap/audio")
async def recap_audio(session_id: str, user: Reader) -> Response:
    return _mp3(await loop.recap_audio(user, session_id))


@router.post("/verdicts/{verdict_id}/override", response_model=Report)
async def override(verdict_id: str, body: OverrideIn, user: Reader) -> dict[str, Any]:
    return await loop.override(user, verdict_id, body.label, body.note)


@router.post("/sessions/{session_id}/seal", response_model=Report)
async def seal(session_id: str, body: SealIn, user: Reader) -> dict[str, Any]:
    return await loop.close(user, session_id, body.takeaway, body.action_line, body.open_question)


@router.get("/sessions/{session_id}/trace", response_model=TraceOut)
async def trace(session_id: str, user: Reader) -> dict[str, Any]:
    """Show the working: steps, probabilities, what the student was sent, time and cost."""
    return await loop.trace(user, session_id)


@router.post("/speech", response_model=Heard)
async def speech(user: Reader, file: Audio, session_id: Annotated[str | None, Form()] = None) -> dict[str, Any]:
    """Words for one short clip: an answer, a takeaway or a review. Nothing is stored."""
    return await loop.listen(user, await _read(file), session_id)
