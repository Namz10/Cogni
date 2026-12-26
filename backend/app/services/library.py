"""The library: complete public-domain works in sittings of two or three minutes.

Each sitting's ideas were found and checked once, by the real Archivist (scripts/make_library.py). So closing the book
costs nothing and needs no wait. What the reader says next is transcribed, judged and questioned live.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.db.repos import books, capture
from app.domain.sittings import PAGES_PER_SITTING, pages_of
from app.errors import AppError, not_found
from app.services import habit
from app.services.auth import new_id

FOLDER = Path(__file__).resolve().parents[1] / "library"
ORDER = ("speckled-band", "kabuliwala", "bade-ghar-ki-beti", "meditations-2")


@lru_cache
def _works() -> dict[str, dict[str, Any]]:
    return {slug: json.loads((FOLDER / f"{slug}.json").read_text(encoding="utf-8")) for slug in ORDER}


def _work(slug: str) -> dict[str, Any]:
    if (work := _works().get(slug)) is None:
        raise not_found("book")
    return work


def _part(slug: str, sitting: int) -> dict[str, Any]:
    parts = _work(slug)["parts"]
    if not 1 <= sitting <= len(parts):
        raise not_found("sitting")
    return dict(parts[sitting - 1])


async def shelf(conn: capture.Conn, user: dict[str, Any]) -> list[dict[str, Any]]:
    """Every work, with how far this reader has got."""
    done: dict[str, set[int]] = {}
    for r in await books.library_pages(conn, user["id"]):
        done.setdefault(r["library_slug"], set()).add(r["page_to"] // PAGES_PER_SITTING)
    return [{**{k: w[k] for k in ("title", "author", "year", "lang", "lens", "hook")}, "slug": slug, "sittings": len(w["parts"]),
             "words": sum(p["words"] for p in w["parts"]), "done": sorted(done.get(slug, set()))} for slug, w in _works().items()]


def read(slug: str, sitting: int) -> dict[str, Any]:
    work, part = _work(slug), _part(slug, sitting)
    return {"slug": slug, "title": work["title"], "author": work["author"], "lang": work["lang"], "sitting": sitting, "sittings": len(work["parts"]),
            "words": part["words"], "page_from": pages_of(sitting)[0], "pages": part["pages"]}


async def finish(conn: capture.Conn, user: dict[str, Any], slug: str, sitting: int, request_id: str | None) -> tuple[dict[str, Any], bool]:
    """The reader closed the book: count the pages and get this sitting's ideas ready for the retelling."""
    work, part = _work(slug), _part(slug, sitting)
    book = await books.by_slug(conn, user["id"], slug) or await books.create(conn, user["id"], new_id(), {
        "title": work["title"], "author": work["author"], "total_pages": len(work["parts"]) * PAGES_PER_SITTING, "book_lang": work["lang"],
        "lens": work["lens"], "hunt_question": None, "library_slug": slug})
    if book["status"] != "reading":
        await books.update(conn, user["id"], book["id"], {"status": "reading"})
    first, last = pages_of(sitting)
    session, created = await habit.log_pages(conn, user, request_id, book["id"], first, last, None, None)
    if session["book_id"] != book["id"]:
        raise AppError(409, "request_reused", "That request was already used for another book.")
    if created:
        await capture.add_ideas(conn, user["id"], book["id"], session["id"], [{**i, "id": new_id()} for i in part["ideas"]])
        await capture.add_traces(conn, session["id"], [(a, n, t, s) for a, n, t, s in part["trace"]])
        await capture.update_session(conn, user["id"], session["id"], 0, state="retelling" if part["ideas"] else "logged", verified_pages=PAGES_PER_SITTING,
                                     keyterms=part["keyterms"], rejected_count=part["rejected_count"])
        session["state"] = "retelling" if part["ideas"] else "logged"
    return session, created
