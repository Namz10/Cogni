from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, File, Form, UploadFile

from app.api.deps import Reader
from app.api.schemas import CaptureStatus
from app.errors import AppError
from app.services import capture, uploads

router = APIRouter()


@router.post("/sessions/{session_id}/pages", status_code=202, response_model=CaptureStatus)
async def add_pages(session_id: str, user: Reader, files: Annotated[list[UploadFile], File()], page_nos: Annotated[list[int], Form()],
                    pdf_pages: Annotated[list[int] | None, Form()] = None) -> dict[str, Any]:
    """1 to 6 photos, or one PDF. `page_nos` are the numbers printed on the pages; `pdf_pages` picks pages from a longer PDF."""
    if sum(f.size or 0 for f in files) > uploads.MAX_TOTAL_BYTES:
        raise AppError(413, "upload_too_large", "Those files are over 4 MB together. Send fewer pages.")
    await capture.sweep()
    return await capture.upload(user, session_id, [await f.read() for f in files], page_nos, pdf_pages)


@router.get("/sessions/{session_id}/status", response_model=CaptureStatus)
async def status(session_id: str, user: Reader) -> dict[str, Any]:
    """Poll every few seconds while the state is `capturing`. Each poll moves the work forward one step."""
    return await capture.advance(user, session_id)
