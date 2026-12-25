"""Upload checks in pure Python, and short-lived private storage in Vercel Blob."""

from __future__ import annotations

import io
import secrets
from typing import Literal

from PIL import Image, ImageOps, UnidentifiedImageError

from app.errors import AppError

Kind = Literal["jpeg", "png", "pdf", "wav"]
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
    return None


def check(files: list[bytes], allowed: set[Kind]) -> list[Kind]:
    if not files or any(not f for f in files):
        raise AppError(422, "empty_upload", "That file is empty.")
    if sum(map(len, files)) > MAX_TOTAL_BYTES:
        raise AppError(413, "upload_too_large", "Those files are over 4 MB together. Send fewer pages.")
    kinds = [sniff(f) for f in files]
    if any(k is None or k not in allowed for k in kinds):
        raise AppError(415, "unsupported_file", f"Use one of these: {', '.join(sorted(allowed))}.")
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


async def store(data: bytes, suffix: str, content_type: str) -> str:
    """Save under an unguessable name in the private store and return its path."""
    from vercel import blob

    saved = await blob.put_blob(f"tmp/{secrets.token_urlsafe(24)}.{suffix}", data, access="private", content_type=content_type)
    return str(saved.pathname)


async def discard(path: str) -> None:
    from vercel import blob

    await blob.delete_blob(path)
