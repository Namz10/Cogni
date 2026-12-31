from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, File, Form, Response, UploadFile

from app.api.deps import Reader
from app.api.schemas import Doubt, DoubtIn, DoubtRoom, Spoken
from app.errors import AppError
from app.services import doubts, uploads

router = APIRouter()


@router.get("/books/{book_id}/doubts", response_model=DoubtRoom)
async def room(book_id: str, user: Reader) -> dict[str, Any]:
    """The pages Lumen can see, and past answers. While `reading` is above 0, ask again every couple of seconds."""
    return await doubts.room(user, book_id)


@router.post("/books/{book_id}/doubts", status_code=201, response_model=Doubt)
async def ask(book_id: str, body: DoubtIn, user: Reader) -> dict[str, Any]:
    return await doubts.ask(user, book_id, body.question, body.sitting, body.spot, body.read_to, body.words)


@router.post("/books/{book_id}/doubts/pages", status_code=202, response_model=DoubtRoom)
async def add_pages(book_id: str, user: Reader, files: Annotated[list[UploadFile], File()], page_nos: Annotated[list[int], Form()],
                    pdf_pages: Annotated[list[int] | None, Form()] = None) -> dict[str, Any]:
    """Pages to ask about. They start no check and count towards nothing."""
    if sum(f.size or 0 for f in files) > uploads.MAX_TOTAL_BYTES:
        raise AppError(413, "upload_too_large", "That is over 4 MB. Send less at once.")
    return await doubts.add_pages(user, book_id, [await f.read() for f in files], page_nos, pdf_pages)


@router.post("/books/{book_id}/doubts/hear", response_model=Spoken)
async def hear(book_id: str, user: Reader, file: Annotated[UploadFile, File()], sitting: Annotated[int | None, Form()] = None,
               spot: Annotated[list[int] | None, Form(min_length=2, max_length=2)] = None) -> dict[str, Any]:
    if (file.size or 0) > uploads.MAX_TOTAL_BYTES:
        raise AppError(413, "upload_too_large", "That was too long to hear in one go.")
    return await doubts.hear(user, book_id, await file.read(), sitting, spot)


@router.post("/doubts/{doubt_id}/simpler", status_code=201, response_model=Doubt)
async def simpler(doubt_id: str, user: Reader) -> dict[str, Any]:
    return await doubts.simpler(user, doubt_id)


@router.get("/doubts/{doubt_id}/audio")
async def audio(doubt_id: str, user: Reader) -> Response:
    # The words of an answer never change, so the browser may keep the sound and we pay for it once.
    return Response(await doubts.voice(user, doubt_id), media_type="audio/mpeg", headers={"Cache-Control": "private, max-age=86400"})


@router.delete("/doubts/{doubt_id}", status_code=204)
async def forget(doubt_id: str, user: Reader) -> None:
    await doubts.forget(user, doubt_id)
