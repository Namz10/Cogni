"""Upload checks in pure Python, and short-lived private storage in Vercel Blob."""

from __future__ import annotations

import io
import os
import secrets
from collections.abc import Set
from typing import Literal

import img2pdf
from PIL import Image, ImageOps, UnidentifiedImageError
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PyPdfError
from vercel import blob

from app.errors import AppError

Kind = Literal["jpeg", "png", "pdf", "wav", "webm", "mp4", "mp3"]
AUDIO: frozenset[Kind] = frozenset({"wav", "webm", "mp4", "mp3"})
MAX_TOTAL_BYTES = 4_000_000  # Vercel refuses request bodies over 4.5 MB
MAX_PIXELS = 40_000_000
LONG_EDGE = 1400


def sniff(data: bytes) -> Kind | None:
    """Identify a file by its first bytes. Names and declared types are never trusted."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    if data.startswith(b"\x1aE\xdf\xa3"):
        return "webm"
    if data[4:8] == b"ftyp":
        return "mp4"
    if data.startswith((b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2")):
        return "mp3"
    return None


def check(files: list[bytes], allowed: Set[Kind]) -> list[Kind]:
    if not files or any(not f for f in files):
        raise AppError(422, "empty_upload", "That file is empty.")
    if sum(map(len, files)) > MAX_TOTAL_BYTES:
        raise AppError(413, "upload_too_large", "That is over 4 MB. Send less at once.")
    kinds = [sniff(f) for f in files]
    if any(k is None or k not in allowed for k in kinds):
        raise AppError(415, "unsupported_file", "That recording can't be read. Try again, or type instead." if allowed <= AUDIO else "That file can't be read. Use a JPEG or PNG photo, or a PDF.")
    return [k for k in kinds if k is not None]


def clean_image(data: bytes) -> bytes:
    """Decode and re-encode as JPEG, which drops EXIF (including location) and anything hidden in the file."""
    try:
        with Image.open(io.BytesIO(data), formats=("JPEG", "PNG")) as img:
            if img.width * img.height > MAX_PIXELS:
                raise AppError(413, "image_too_large", "That photo is too large. Use a smaller one.")
            upright = ImageOps.exif_transpose(img).convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise AppError(415, "unreadable_image", "I couldn't open that photo. Retake?") from None
    upright.thumbnail((LONG_EDGE, LONG_EDGE), Image.Resampling.LANCZOS)
    upright.info.clear()
    out = io.BytesIO()
    upright.save(out, "JPEG", quality=85)
    return out.getvalue()


def pdf_pages(data: bytes, wanted: list[int] | None, expected: int) -> bytes:
    """Copy the chosen pages (from 1) into a new PDF, leaving metadata, forms and attachments behind."""
    try:
        source = PdfReader(io.BytesIO(data))
        if source.is_encrypted:
            raise AppError(415, "locked_pdf", "That PDF is locked. Upload an unlocked copy.")
        total = len(source.pages)
        chosen = wanted or list(range(1, total + 1))
        if len(chosen) != expected or any(not 1 <= n <= total for n in chosen):
            raise AppError(422, "page_count_mismatch", f"That PDF has {total} pages. Give one page number for each page you want read.")
        writer = PdfWriter()
        for n in chosen:
            page = writer.add_page(source.pages[n - 1])
            for key in ("/Annots", "/AA"):
                page.pop(key, None)
        out = io.BytesIO()
        writer.write(out)
    except (PyPdfError, ValueError, KeyError, TypeError, RecursionError, AttributeError):
        raise AppError(415, "unreadable_pdf", "I couldn't open that PDF.") from None
    return out.getvalue()


def images_to_pdf(images: list[bytes]) -> bytes:
    return bytes(img2pdf.convert(images))


def storage_configured() -> bool:
    return bool(os.environ.get("BLOB_READ_WRITE_TOKEN") or os.environ.get("BLOB_STORE_ID"))


async def store(data: bytes, suffix: str, content_type: str) -> str:
    """Save under an unguessable name in the private store and return its path."""
    saved = await blob.put_blob(f"tmp/{secrets.token_urlsafe(24)}.{suffix}", data, access="private", content_type=content_type)
    return str(saved.pathname)


async def fetch(path: str) -> bytes:
    return bytes((await blob.get_blob(path, access="private")).content)


async def discard(path: str) -> None:
    await blob.delete_blob(path)
