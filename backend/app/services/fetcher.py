"""Fetching a free book from Project Gutenberg's mirrors, which exist for programs like this one. Its main site is for people only."""

from __future__ import annotations

import asyncio
import logging
import re

import httpx

from app.domain.bookcut import CannotCut, Part, chapters, cut
from app.errors import AppError

log = logging.getLogger("cogni.fetcher")

# Both hold the same files. The first is quicker from Frankfurt.
MIRRORS = ("https://mirror.cs.odu.edu/gutenberg-epub/{n}/pg{n}-images.html", "https://gutenberg.pglaf.org/cache/epub/{n}/pg{n}-images.html")
WHO = {"User-Agent": "Cogni/1.0 (+https://cogni-tau-six.vercel.app)"}  # the sites ask who is calling
MAX_BYTES, MAX_SECONDS = 15_000_000, 25
MIN_WORDS, MAX_WORDS = 1_000, 700_000
_PROTECTED = re.compile(r"this is a copyrighted project gutenberg", re.IGNORECASE)


async def download(url: str, client: httpx.AsyncClient) -> bytes:
    """One page, never more than MAX_BYTES, and never from anywhere a redirect might lead."""
    body = bytearray()
    async with client.stream("GET", url) as r:
        if r.status_code != 200:
            raise httpx.HTTPStatusError(f"status {r.status_code}", request=r.request, response=r)
        async for piece in r.aiter_bytes():
            body += piece
            if len(body) > MAX_BYTES:
                raise CannotCut("too big")
    return bytes(body)


def new_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(headers=WHO, timeout=httpx.Timeout(10), follow_redirects=False)


async def gutenberg(number: int) -> tuple[str, list[Part]]:
    """(where it came from, its parts)."""
    async with new_client() as client:
        for mirror in MIRRORS:
            url = mirror.format(n=number)
            try:
                page = await asyncio.wait_for(download(url, client), MAX_SECONDS)
            except (httpx.HTTPError, TimeoutError) as e:
                log.warning("mirror failed: %s %s", type(e).__name__, e)
                continue
            except CannotCut:
                raise _unreadable() from None
            return url, await asyncio.to_thread(open_book, page.decode("utf-8", "replace"))
    raise AppError(503, "book_unreachable", "We couldn't reach the free library just now. Try again in a minute.", True)


def open_book(html: str) -> list[Part]:
    if _PROTECTED.search(html[:20_000]):
        raise AppError(404, "book_protected", "This edition is still in copyright.")
    try:
        parts = cut(chapters(html))
    except CannotCut as e:
        log.warning("book not opened: %s", e)
        raise _unreadable() from None
    if not MIN_WORDS <= sum(p.words for p in parts) <= MAX_WORDS:
        raise _unreadable()
    return parts


def _unreadable() -> AppError:
    return AppError(422, "book_unreadable", "We found this book, but its free copy doesn't open cleanly in Cogni. You can still add photos or a PDF of the pages you read.")

