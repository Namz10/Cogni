"""Books read inside Cogni, in sittings of two or three minutes: four that come with it, and any free book a reader asks for.

For the four, each sitting's ideas were found and checked once, by the real Archivist (scripts/make_library.py). For the rest, the same
Archivist works a few sittings ahead of the first reader, and what it finds is shared by everyone who reads that book later.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.agents import archivist, librarian
from app.clock import utcnow
from app.db.pool import transaction
from app.db.repos import books, capture, works
from app.domain.bookcut import Part
from app.domain.passages import lines_with
from app.domain.sittings import PAGES_PER_SITTING, pages_of, sitting_at
from app.domain.text import tidy
from app.domain.titles import AUTHOR_MATCH, TITLE_MATCH, author_score, plain, title_score
from app.errors import AppError, not_found
from app.sarvam.gateway import Caller
from app.services import fetcher, finder, habit
from app.services.auth import new_id

log = logging.getLogger("cogni.library")

FOLDER = Path(__file__).resolve().parents[1] / "library"
ORDER = ("speckled-band", "kabuliwala", "bade-ghar-ki-beti", "meditations-2")
AHEAD = 3  # sittings prepared at a time, counting the one just opened. Each takes about 7 s, and two or three minutes to read
ENOUGH = 3  # ideas that make a sitting worth retelling
LEASE_SECONDS, MAX_ATTEMPTS = 100, 3
WAIT_SECONDS = 25  # when a reader asks for the check and was quicker than we were
NEW_BOOKS_A_DAY, SAMPLE_BOOKS = 3, 1


@lru_cache
def _works() -> dict[str, dict[str, Any]]:
    return {slug: json.loads((FOLDER / f"{slug}.json").read_text(encoding="utf-8")) for slug in ORDER}


def _work(slug: str) -> dict[str, Any]:
    if (work := _works().get(slug)) is None:
        raise not_found("book")
    return work


async def about(conn: capture.Conn, slug: str) -> dict[str, Any]:
    """A book's title, author, languages and length, wherever it came from."""
    if slug in _works():
        work = _work(slug)
        return {**{k: work[k] for k in ("title", "author", "lang", "lens")}, "sittings": len(work["parts"])}
    work = await works.get(conn, slug)
    if work is None:
        raise not_found("book")
    return work


async def part(conn: capture.Conn, slug: str, sitting: int) -> dict[str, Any]:
    if slug in _works():
        parts = _work(slug)["parts"]
        found = {**parts[sitting - 1], "ready": True, "place": None} if 1 <= sitting <= len(parts) else None
    else:
        row = await works.part(conn, slug, sitting)
        found = {**row, **(row["prepared"] or {}), "ready": row["prepared"] is not None, "place": _place(row)} if row else None
    if found is None:
        raise not_found("sitting")
    return found


def parts_of(slug: str) -> list[dict[str, Any]]:
    """Every part of one of the four."""
    return list(_work(slug)["parts"])


async def text_up_to(conn: capture.Conn, slug: str, sitting: int) -> str:
    """Everything up to the end of this part, to look names up in."""
    found = {n: p["pages"] for n, p in enumerate(parts_of(slug)[:sitting], 1)} if slug in _works() else await works.pages_up_to(conn, slug, range(1, sitting + 1))
    return "\n".join(p for n in sorted(found) for page in found[n] for p in page)


async def met_later(conn: capture.Conn, slug: str, finished: Sequence[int], found: set[str]) -> dict[str, list[str]]:
    """Which of these words turn up only in parts they haven't finished, each with a few of the lines it is in there.

    That alone doesn't make it a name: a short book may print "Since" just once, on a later page. What it is can only be told from the lines."""
    if not found:
        return {}
    if slug in _works():
        text = {n: "\n".join(p for page in part["pages"] for p in page) for n, part in enumerate(parts_of(slug), 1)}
        read = "\n".join(text[n] for n in set(finished) & text.keys())
        later = "\n".join(text[n] for n in sorted(text.keys() - set(finished)))
        lines = {w: lines_with(w, later) for w in found if not re.search(rf"\b{re.escape(w)}\b", read)}
    else:
        parts = await works.first_met_later(conn, slug, finished, sorted(found))
        lines = {w: lines_with(w, "\n".join(p for pages in several for page in pages for p in page)) for w, several in parts.items()}
    return {w: some for w, some in sorted(lines.items()) if some}


def _place(row: dict[str, Any]) -> dict[str, Any]:
    return {k: row[k] for k in ("chapter", "chapter_part", "chapter_parts")}


async def shelf(conn: capture.Conn, user: dict[str, Any]) -> list[dict[str, Any]]:
    """The four, and this reader's own finds, with how far they have got."""
    done: dict[str, set[int]] = {}
    for r in await books.library_pages(conn, user["id"]):
        done.setdefault(r["library_slug"], set()).add(r["page_to"] // PAGES_PER_SITTING)
    furthest = {b["library_slug"]: b["last_page"] or 0 for b in await books.list_all(conn, user["id"]) if b["library_slug"]}
    own = await works.many(conn, [s for s in furthest if s not in _works()])

    def after(slug: str, sittings: int) -> int:
        """The part after the furthest one, as on Home: whoever skips ahead goes on from there."""
        n = furthest.get(slug, 0) // PAGES_PER_SITTING + 1
        return n if n <= sittings else 1
    nexts = {w["slug"]: after(w["slug"], w["sittings"]) for w in own}
    places = await works.places(conn, list(nexts.items())) if own else {}
    return [
        *({**{k: w[k] for k in ("title", "author", "lang", "lens")}, "slug": w["slug"], "sittings": w["sittings"], "words": w["words"], "year": None, "hook": "",
           "done": sorted(done.get(w["slug"], set())), "added": True, "next_sitting": nexts[w["slug"]], "next_place": _place(places[w["slug"]]) if w["slug"] in places else None} for w in own),
        *({**{k: w[k] for k in ("title", "author", "year", "lang", "lens", "hook")}, "slug": slug, "sittings": len(w["parts"]),
           "words": sum(p["words"] for p in w["parts"]), "done": sorted(done.get(slug, set())), "added": False, "next_sitting": after(slug, len(w["parts"])), "next_place": None} for slug, w in _works().items())]


async def read(conn: capture.Conn, slug: str, sitting: int) -> dict[str, Any]:
    work, now = await about(conn, slug), await part(conn, slug, sitting)
    return {"slug": slug, "title": work["title"], "author": work["author"], "lang": work["lang"], "sitting": sitting, "sittings": work["sittings"],
            "words": now["words"], "page_from": pages_of(sitting)[0], "pages": now["pages"], "place": now["place"],
            "chapters": [] if slug in _works() else await works.chapters(conn, slug)}


# Finding and opening a book ------------------------------------------------------------------------------------------------------------


def _own_four(title: str, author: str | None) -> list[dict[str, Any]]:
    wanted, by = plain(title), plain(author or "")
    return [{"ref": slug, "title": w["title"], "author": w["author"], "lang": w["lang"], "source": "cogni"} for slug, w in _works().items()
            if title_score(wanted, plain(w["title"])) >= TITLE_MATCH and (not by or author_score(by, plain(w["author"])) >= AUTHOR_MATCH)]


def _as_match(c: dict[str, Any]) -> dict[str, Any]:
    return {"ref": c["slug"], "title": c["title"], "author": c["author"], "lang": c["lang"], "source": "wikisource"}


def classics() -> list[dict[str, Any]]:
    return [_as_match(c) for c in finder.classics()]


def _in_catalogue(title: str, author: str | None) -> tuple[list[dict[str, Any]], bool]:
    """Free copies, and whether we know of one that isn't free. A classic in its own language comes before translations of it."""
    found, originals = finder.search(title, author, utcnow().year), finder.search_classics(title, author)
    return [*map(_as_match, originals), *({"ref": f"pg-{f.number}", "title": f.title, "author": f.author, "lang": "en-IN", "source": "gutenberg"} for f in found if f.free)], any(not f.free for f in found)


def _by_writer(name: str) -> list[dict[str, Any]]:
    own = [{"ref": slug, "title": w["title"], "author": w["author"], "lang": w["lang"], "source": "cogni"} for slug, w in _works().items() if plain(w["author"]) == plain(name)]
    return [*own, *map(_as_match, finder.classics_by(name)),
            *({"ref": f"pg-{f.number}", "title": f.title, "author": f.author, "lang": "en-IN", "source": "gutenberg"} for f in finder.by_author(name, utcnow().year))][:9]


async def find(user: dict[str, Any], title: str, author: str | None) -> dict[str, Any]:
    """What the reader typed first. Only if that finds nothing is the AI asked what they might have meant."""
    if not author and (theirs := await asyncio.to_thread(_by_writer, title)):
        return {"matches": theirs, "protected": False}
    matches, protected = await asyncio.to_thread(_in_catalogue, title, author)
    matches = [*_own_four(title, author), *matches]
    if not matches and not protected:
        meant = await librarian.names(Caller(user["id"], user["is_demo"]), title, author)
        if meant and (plain(meant.english_title), plain(meant.english_author)) != (plain(title), plain(author or "")):
            by = meant.english_author or author
            matches, protected = await asyncio.to_thread(_in_catalogue, meant.english_title, by)
            original, _ = await asyncio.to_thread(_in_catalogue, meant.original_title, meant.original_author)
            matches = [*_own_four(meant.original_title, meant.original_author), *_own_four(meant.english_title, by), *original, *matches]
    return {"matches": list({m["ref"]: m for m in matches}.values())[:3], "protected": protected and not matches}


async def open_book(user: dict[str, Any], ref: str) -> dict[str, Any]:
    """Put a found book on the reader's shelf, fetching its text if nobody has read it here before."""
    async with transaction() as conn:
        if (mine := await books.by_slug(conn, user["id"], ref)) is not None:
            return mine
        known = ref in _works() or await works.get(conn, ref) is not None
        if ref not in _works() and await works.added_today(conn, user["id"]) >= (SAMPLE_BOOKS if user["is_demo"] else NEW_BOOKS_A_DAY):
            raise AppError(429, "too_many_books", "That's enough new books for one day. This one will still be here tomorrow." if not user["is_demo"]
                           else "The sample can open one new book. Make a free account to add more.")
    if not known:
        work, parts = await _fetch(ref)
        async with transaction() as conn:
            await works.add(conn, work, parts)
    async with transaction() as conn:
        return await _to_shelf(conn, user, ref)


async def _fetch(ref: str) -> tuple[dict[str, Any], list[Part]]:
    if (classic := await asyncio.to_thread(finder.open_classic, ref)) is not None:
        return classic
    found = finder.by_number(int(ref[3:]), utcnow().year) if ref.startswith("pg-") and ref[3:].isdigit() else None
    if found is None or not found.free:
        raise not_found("book")
    url, parts = await fetcher.gutenberg(found.number)
    return {"slug": ref, "title": _short(found.title), "author": found.author, "lang": "en-IN", "lens": found.lens, "source_url": url}, parts


def _short(title: str) -> str:
    """"Frankenstein; or, the modern Prometheus" is "Frankenstein" to everyone who reads it."""
    head = finder.SUBTITLE.split(title)[0].strip()
    return head if len(head) >= 3 else title


async def _to_shelf(conn: capture.Conn, user: dict[str, Any], slug: str) -> dict[str, Any]:
    if (book := await books.by_slug(conn, user["id"], slug)) is not None:
        return book
    work = await about(conn, slug)
    return await books.create(conn, user["id"], new_id(), {
        "title": work["title"], "author": work["author"], "total_pages": work["sittings"] * PAGES_PER_SITTING, "book_lang": work["lang"],
        "lens": work["lens"], "hunt_question": None, "library_slug": slug})


# Preparing sittings --------------------------------------------------------------------------------------------------------------------


async def prepare(user: dict[str, Any], slug: str, sitting: int, ahead: int = AHEAD) -> None:
    """Find the ideas in this sitting and the next ones. Quietly does nothing for whatever is ready or already under way."""
    if slug in _works():
        return
    for n in range(sitting, sitting + ahead):  # one at a time: Sarvam limits calls a minute, and the reader needs the first one first
        try:
            await _prepare_one(user, slug, n)
        except AppError as e:
            log.warning("preparing %s stopped: %s", slug, e.code)
            return


async def _prepare_one(user: dict[str, Any], slug: str, n: int) -> None:
    async with transaction() as conn:
        work = await works.get(conn, slug)
        row = await works.lease(conn, slug, n, LEASE_SECONDS, MAX_ATTEMPTS) if work else None
        before = await works.part(conn, slug, n - 1) if row else None
    if work is None or row is None:
        return
    first = pages_of(n)[0]
    pages = {first + i: "\n\n".join(p) for i, p in enumerate(row["pages"])}
    terms = (before["prepared"] or {}).get("keyterms", []) if before else []
    ideas: list[archivist.Idea] = []
    keyterms: list[str] = []
    rejected, trace, error = 0, [], None
    for _ in range(2):  # the model has thin days: a second look, told what it already has
        ctx = archivist.Context(Caller(user["id"], user["is_demo"]), pages, work["lens"], None, terms, can_ask_retake=False, known=[i.text for i in ideas], known_quotes=[i.quote for i in ideas])
        try:
            await archivist.extract(ctx, f"{work['title']}, {row['chapter']}" if row["chapter"] else work["title"])  # "Jonathan Harker's Journal" says who "I" is
        except AppError as e:
            error = e
        except asyncio.CancelledError:  # whoever asked stopped waiting. The next one must be able to start at once
            async with transaction() as conn:
                await works.let_go(conn, slug, n, count_it=False)
            raise
        ideas += ctx.accepted
        keyterms = archivist.merge_terms(keyterms, ctx.keyterms)
        rejected += ctx.rejected_count
        trace += ctx.trace.steps
        if len(ideas) >= ENOUGH or error:
            break
    async with transaction() as conn:
        if not ideas or (error and len(ideas) < ENOUGH):  # only a part that was read properly and gave nothing counts as a failed attempt
            await works.let_go(conn, slug, n, count_it=error is None or not (error.retryable or error.status == 402))
        else:
            await works.ready(conn, slug, n, {"ideas": _best(ideas, pages), "keyterms": keyterms, "rejected_count": rejected, "trace": trace})
    if error and len(ideas) < ENOUGH:
        raise error


def _best(ideas: Sequence[archivist.Idea], pages: Mapping[int, str]) -> list[dict[str, Any]]:
    """At most six, and at most four of them core, as for the four books that come with Cogni. In the order of the book, so they tell the story again."""
    core, out = 0, []
    for i in sorted(sorted(ideas, key=lambda i: -i.importance)[:6], key=lambda i: (i.page_no, tidy(pages[i.page_no]).find(i.quote))):
        core += i.in_queue
        out.append({**asdict(i), "in_queue": i.in_queue and core <= 4})
    return out


async def ready_to_check(user: dict[str, Any], slug: str, sitting: int) -> None:
    """Before a check: make sure there is something to check against. Usually there is, and this costs one query."""
    async def is_ready() -> bool:
        async with transaction() as conn:
            now = await part(conn, slug, sitting)
        return bool(now["ready"]) or now["attempts"] >= MAX_ATTEMPTS

    if await is_ready():
        return
    try:
        async with asyncio.timeout(WAIT_SECONDS):
            while True:
                try:
                    await _prepare_one(user, slug, sitting)
                except AppError as e:
                    if e.status == 402:
                        raise AppError(402, e.code, "Your pages count, but today's AI allowance is used up. You can have this part checked tomorrow.") from None
                if await is_ready():
                    return
                await asyncio.sleep(1.5)  # another request is preparing it, or Sarvam is busy
    except TimeoutError:
        raise AppError(503, "part_not_ready", "Cogni is still getting the check ready for this part. Try again in a few seconds.", True) from None


async def finish(conn: capture.Conn, user: dict[str, Any], slug: str, sitting: int, request_id: str | None) -> tuple[dict[str, Any], bool]:
    """The reader closed the book: count the pages. Nothing is waited for, because they may not want a check at all."""
    await part(conn, slug, sitting)  # there is such a part
    book = await _to_shelf(conn, user, slug)
    first, last = pages_of(sitting)
    session, created = await habit.log_pages(conn, user, request_id, book["id"], first, last, None, None)
    if session["book_id"] != book["id"]:
        raise AppError(409, "request_reused", "That request was already used for another book.")
    if created and last >= (book["total_pages"] or last + 1):
        await books.update(conn, user["id"], book["id"], {"status": "finished"})
    return session, created


async def attach(conn: capture.Conn, user: dict[str, Any], session: dict[str, Any]) -> None:
    """The ideas of the part that was read, ready for the retelling. The session row must be locked."""
    now = await part(conn, session["library_slug"], sitting_at(session["page_to"]))
    ideas = now.get("ideas") or []
    await capture.add_ideas(conn, user["id"], session["book_id"], session["id"], [{**i, "id": new_id()} for i in ideas])
    await capture.add_traces(conn, session["id"], [(a, n, t, s) for a, n, t, s in now.get("trace") or []])
    await capture.update_session(conn, user["id"], session["id"], session["version"], state="retelling" if ideas else "logged", verified_pages=PAGES_PER_SITTING if ideas else 0,
                                 keyterms=now.get("keyterms") or [], rejected_count=now.get("rejected_count") or 0, checking=True)
