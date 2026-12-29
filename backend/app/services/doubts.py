"""Ask Lumen: one doubt, one answer, from the pages a reader has already read.

This file decides what counts as read. In a book that is read here: the parts that were finished, and the open one up to the paragraph
that was tapped. In a book of the reader's own: the pages they added. It takes nothing from the memory check but the text of those pages.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import re
from collections.abc import Sequence
from typing import Any

from app.agents import lumen
from app.db.pool import transaction
from app.db.repos import books, capture, works
from app.db.repos import doubts as repo
from app.domain.passages import Passage, names_in, passages
from app.domain.sittings import PAGES_PER_SITTING, pages_of
from app.domain.text import spoken_language
from app.errors import AppError, not_found
from app.sarvam import dictate, docai, embeddings, tts
from app.sarvam.gateway import Caller
from app.services import library, uploads
from app.services.auth import new_id

log = logging.getLogger("cogni.doubts")

MAX_PAGES = 6
GIVE_UP_SECONDS = 300
NEAREST = 8  # earlier passages looked up for one question
OWN_WORDS = 6_000  # words of the reader's own pages sent with one question: about fifteen pages, the latest ones
VOICE_CHARS = 900
_SPENT = frozenset({"user_cap_reached", "global_cap_reached", "ai_credits_exhausted"})
HAND_WORDS = 500  # of the page in front of them, to tell what kind of question it is


def _caller(user: dict[str, Any]) -> Caller:
    return Caller(user["id"], user["is_demo"])


def _plainly(e: AppError) -> AppError:
    return AppError(e.status, e.code, "That's all Lumen can answer today. Your answers so far are saved, and there's more tomorrow.") if e.code in _SPENT else e


async def _book(conn: repo.Conn, user: dict[str, Any], book_id: str) -> dict[str, Any]:
    book = await books.get(conn, user["id"], book_id)
    if book is None:
        raise not_found("book")
    return book


async def _finished(conn: repo.Conn, user: dict[str, Any], slug: str) -> set[int]:
    return {r["page_to"] // PAGES_PER_SITTING for r in await books.library_pages(conn, user["id"]) if r["library_slug"] == slug}


# The room: what Lumen has to go on for this book


async def room(user: dict[str, Any], book_id: str) -> dict[str, Any]:
    """Also moves the reading of new pages on by one step, so polling this is all a screen needs to do."""
    await _read_pages(user, book_id)
    async with transaction() as conn:
        book = await _book(conn, user, book_id)
        own: list[dict[str, Any]] = []
        parts = 0
        if book["library_slug"]:
            parts = len(await _finished(conn, user, book["library_slug"]))
        else:
            own = await repo.pages(conn, user["id"], book_id)
        ready = {p["page_no"] for p in own if p["status"] == "ready"}
        if not book["library_slug"]:
            ready |= {p["page_no"] for p in await repo.pages_for_a_check(conn, user["id"], book_id)}
        return {"book": book, "parts_read": parts, "pages": sorted(ready), "reading": sum(p["status"] == "reading" for p in own),
                "unreadable": sorted(p["page_no"] for p in own if p["status"] == "failed"), "doubts": await repo.of_book(conn, user["id"], book_id)}


async def add_pages(user: dict[str, Any], book_id: str, files: list[bytes], page_nos: list[int], pdf_pages: list[int] | None) -> dict[str, Any]:
    if not 1 <= len(page_nos) <= MAX_PAGES or len(set(page_nos)) != len(page_nos) or not all(1 <= n <= 20_000 for n in page_nos):
        raise AppError(422, "bad_page_numbers", f"Give 1 to {MAX_PAGES} different page numbers.")
    kinds = uploads.check(files, {"jpeg", "png", "pdf"})
    is_pdf = kinds[0] == "pdf"
    if is_pdf and len(files) != 1:
        raise AppError(422, "mixed_upload", "Send photos or one PDF, not both.")
    if not is_pdf and ("pdf" in kinds or len(files) != len(page_nos) or pdf_pages):
        raise AppError(422, "page_count_mismatch", "Give one page number for each photo.")
    async with transaction() as conn:
        await repo.purge(conn)
        book = await _book(conn, user, book_id)
        if book["library_slug"]:
            raise AppError(409, "pages_not_needed", "Cogni already has the pages of this book.")
        if is_pdf:
            whole = hashlib.sha256(files[0]).hexdigest()
            hashes = [hashlib.sha256(f"{whole}:{n}".encode()).hexdigest() for n in pdf_pages or range(1, len(page_nos) + 1)]
        else:
            hashes = [hashlib.sha256(f).hexdigest() for f in files]
        known = await capture.cached(conn, user["id"], hashes, book["book_lang"])  # the same photo was read for a check, or a minute ago
    missing = [i for i, h in enumerate(hashes) if h not in known]
    job = None
    if missing:
        if is_pdf:
            chosen = pdf_pages or list(range(1, len(page_nos) + 1))
            pdf = await asyncio.to_thread(uploads.pdf_pages, files[0], [chosen[i] for i in missing] if pdf_pages or len(missing) < len(page_nos) else None, len(missing))
        else:
            pdf = await asyncio.to_thread(uploads.images_to_pdf, list(await asyncio.gather(*(asyncio.to_thread(uploads.clean_image, files[i]) for i in missing))))
        job = await docai.submit(_caller(user), pdf, len(missing), book["book_lang"], new_id())
    async with transaction() as conn:
        await repo.add_pages(conn, user["id"], book_id, [
            {"id": new_id(), "page_no": n, "sha256": h, "position": missing.index(i) + 1 if i in missing else None, "remote_job_id": job if i in missing else None,
             "status": "reading" if i in missing else "ready", "page_text": known.get(h)} for i, (n, h) in enumerate(zip(page_nos, hashes, strict=True))])
    return await room(user, book_id)


async def _read_pages(user: dict[str, Any], book_id: str) -> None:
    """Collect the text of pages that Document AI has finished. Two tabs doing this at once write the same text twice, which is harmless."""
    async with transaction() as conn:
        book = await _book(conn, user, book_id)
        waiting = [p for p in await repo.pages(conn, user["id"], book_id) if p["status"] == "reading"]
    for job in {p["remote_job_id"] for p in waiting}:
        mine = [p for p in waiting if p["remote_job_id"] == job]
        texts: dict[int, str] = {}
        try:
            state = await docai.status(_caller(user), job)
            done = state.finished or state.failed
            if state.finished:
                texts = await docai.page_texts(_caller(user), job)
        except AppError as e:  # the rest of the room must not wait for this
            log.warning("page reading is unavailable: %s", e.code)
            done = False
        if not done and mine[0]["age_seconds"] <= GIVE_UP_SECONDS:
            continue
        async with transaction() as conn:
            for p in mine:
                text = texts.get(p["position"], "").strip()
                await repo.set_page(conn, user["id"], p["id"], text or None)
                if text:
                    await capture.cache(conn, user["id"], p["sha256"], book["book_lang"], text)


# Asking


async def hear(user: dict[str, Any], book_id: str, data: bytes, sitting: int | None, spot: list[int] | None = None) -> dict[str, Any]:
    """A spoken doubt as a clean question. The sound isn't kept, and the reader can correct the words before asking."""
    kind = uploads.check([data], uploads.AUDIO)[0]
    async with transaction() as conn:
        book = await _book(conn, user, book_id)
        near: list[list[str]] = []
        if book["library_slug"] and sitting:
            near = await _library_part(conn, book["library_slug"], sitting)
            if spot:
                near = _up_to(near, spot)[0]
            elif sitting not in await _finished(conn, user, book["library_slug"]):
                near = []  # a name further down the page would be one they haven't met
    names = sorted(names_in("\n".join(p for page in near for p in page)))
    try:
        text = await dictate.write_down(_caller(user), data, kind, names)
    except AppError as e:
        raise _plainly(e) from None
    if not text:
        raise AppError(422, "no_speech", "I didn't hear any words. Try again, or type it.")
    return {"text": text}


async def ask(user: dict[str, Any], book_id: str, question: str, sitting: int | None, spot: list[int] | None, read_to: list[int] | None = None) -> dict[str, Any]:
    async with transaction() as conn:
        book = await _book(conn, user, book_id)
    return await _answer(user, book, question, sitting, spot, None, read_to)


async def simpler(user: dict[str, Any], doubt_id: str) -> dict[str, Any]:
    """The same doubt, explained more simply, from the same pages."""
    old = await one(user, doubt_id)
    if not old["found"]:
        raise AppError(409, "nothing_to_simplify", "There's no explanation to make simpler.")
    async with transaction() as conn:
        book = await _book(conn, user, old["book_id"])
    return await _answer(user, book, old["question"], old["sitting"], old["spot"], old)


async def _answer(user: dict[str, Any], book: dict[str, Any], question: str, sitting: int | None, spot: list[int] | None, old: dict[str, Any] | None,
                  read_to: list[int] | None = None) -> dict[str, Any]:
    caller, slug = _caller(user), book["library_slug"]
    try:
        if slug:
            kind, (read, about, seen) = await asyncio.gather(_kind(user, book, question, old, sitting, spot), _library_pages(user, slug, question, sitting, spot, read_to))
        else:
            kind, (read, about, seen) = await asyncio.gather(_kind(user, book, question, old, sitting, spot), _own_pages(user, book))
        if not read:
            raise AppError(409, "no_pages_yet", "Lumen needs the pages you've read first.")

        async def later(names: set[str]) -> bool:
            if not slug:
                return False
            async with transaction() as conn:
                return await library.named_later(conn, slug, seen, names)

        doubt = lumen.Doubt(question, read, about, old["answer"] if old else None, user["speak_lang"])
        said = await lumen.answer(caller, doubt, kind, later)
    except AppError as e:
        raise _plainly(e) from None
    async with transaction() as conn:
        return await repo.add(conn, user["id"], {
            "id": new_id(), "book_id": book["id"], "kind": said.kind, "question": question, "answer": said.text, "found": said.found, "quote": said.quote,
            "page_no": said.page_no, "sitting": sitting if slug else None, "spot": spot if slug else None})


async def _kind(user: dict[str, Any], book: dict[str, Any], question: str, old: dict[str, Any] | None, sitting: int | None, spot: list[int] | None) -> str:
    """Told with the page in front of them: without it, a question about a book's argument looks like small talk."""
    if old:
        return str(old["kind"])
    if slug := book["library_slug"]:
        async with transaction() as conn:
            part = sitting or max(await _finished(conn, user, slug), default=0)
            pages = await _library_part(conn, slug, part) if part else []
        near = "\n".join(p for page in (_up_to(pages, spot)[0] if spot else [] if sitting else pages) for p in page)
    else:
        near = "\n".join(t for _, t in (await _own_pages(user, book))[0])
    return await lumen.sort(_caller(user), question, " ".join(near.split()[-HAND_WORDS:]))


async def _own_pages(user: dict[str, Any], book: dict[str, Any]) -> tuple[list[Passage], None, list[int]]:
    async with transaction() as conn:
        found = {p["page_no"]: p["page_text"] for p in await repo.pages_for_a_check(conn, user["id"], book["id"])}
        found |= {p["page_no"]: p["page_text"] for p in await repo.pages(conn, user["id"], book["id"]) if p["status"] == "ready"}
    kept: list[Passage] = []
    for page, text in sorted(found.items(), reverse=True):
        if kept and sum(len(t.split()) for _, t in kept) + len(text.split()) > OWN_WORDS:
            break
        kept.append((page, text))
    return kept[::-1], None, []


async def _library_part(conn: repo.Conn, slug: str, n: int) -> list[list[str]]:
    return list((await library.part(conn, slug, n))["pages"])


def _up_to(pages: list[list[str]], spot: list[int]) -> tuple[list[list[str]], str]:
    """The pages up to the tapped paragraph, and that paragraph. Nothing after it."""
    page, line = spot
    if not (0 <= page < len(pages) and 0 <= line < len(pages[page])):
        raise not_found("paragraph")
    return [*pages[:page], pages[page][:line + 1]], pages[page][line]


async def _library_pages(user: dict[str, Any], slug: str, question: str, sitting: int | None, spot: list[int] | None,
                         read_to: list[int] | None = None) -> tuple[list[Passage], str | None, list[int]]:
    """(pages to answer from, the paragraph that was tapped, every part read to its end)."""
    async with transaction() as conn:
        done = await _finished(conn, user, slug)
        open_part = await _library_part(conn, slug, sitting) if sitting else []
        about = None
        if sitting and spot:
            about = _up_to(open_part, spot)[1]
            if sitting not in done:  # opened again, all of it has been read
                open_part = _up_to(open_part, max(spot, read_to or spot))[0]
        elif sitting and sitting not in done:
            open_part = []  # opened, but nothing says how much of it was read
        earlier = sorted(done - ({sitting} if sitting else set()))
        if sitting:
            earlier = [n for n in earlier if n < sitting]  # reading part 3 again, the reader may have forgotten part 9
        near = await _parts(conn, slug, earlier[-1:] if open_part else earlier[-2:])
        far = await _parts(conn, slug, [n for n in earlier if n not in near])
    seen = [*earlier, *([sitting] if sitting and open_part and not spot else [])]
    close = [p for n, pages in sorted(near.items()) for p in passages(pages, pages_of(n)[0])]
    close += passages(open_part, pages_of(sitting)[0]) if sitting else []
    return [*(await _search(_caller(user), slug, question, about, far) if far else []), *close], about, seen


async def _parts(conn: repo.Conn, slug: str, numbers: Sequence[int]) -> dict[int, list[list[str]]]:
    if slug in library.ORDER:
        return {n: await _library_part(conn, slug, n) for n in numbers}
    return await works.pages_up_to(conn, slug, numbers) if numbers else {}


async def _search(caller: Caller, slug: str, question: str, about: str | None, parts: dict[int, list[list[str]]]) -> list[Passage]:
    """The earlier passages closest to the question, in reading order, and the first one that names whoever is asked about."""
    cut = {n: passages(pages, pages_of(n)[0]) for n, pages in parts.items()}
    everything = [p for n in sorted(cut) for p in cut[n]]
    chosen: set[int] = set()
    asked = {w for w in re.findall(r"[A-Z][a-zà-öø-ÿ]{2,}", question)}
    for name in asked:
        first = next((i for i, (_, text) in enumerate(everything) if re.search(rf"\b{re.escape(name)}\b", text)), None)
        if first is not None and len(chosen) < 2:
            chosen.add(first)
    try:
        async with transaction() as conn:
            kept = await repo.vectors(conn, slug, list(cut))
        missing = [n for n in cut if n not in kept]
        (wanted,), new = await asyncio.gather(embeddings.embed(caller, [f"{question} {about or ''}"[:1500]], "question"),
                                              embeddings.embed(caller, [t for n in missing for _, t in cut[n]], "passage"))
        fresh, at = {}, 0
        for n in missing:
            fresh[n] = embeddings.pack(new[at:at + len(cut[n])])
            at += len(cut[n])
        if fresh:
            async with transaction() as conn:
                await repo.keep_vectors(conn, slug, fresh)
        vectors = [v for n in sorted(cut) for v in embeddings.unpack((fresh | kept)[n])]
        best = sorted(range(len(vectors)), key=lambda i: -embeddings.likeness(wanted, vectors[i]))
        chosen |= set(best[:NEAREST])
    except AppError as e:
        if e.code in _SPENT:
            raise
        log.warning("search failed, answering from the nearest pages: %s", e.code)
    return [everything[i] for i in sorted(chosen)]


# Afterwards


async def one(user: dict[str, Any], doubt_id: str) -> dict[str, Any]:
    async with transaction() as conn:
        doubt = await repo.get(conn, user["id"], doubt_id)
    if doubt is None:
        raise not_found("doubt")
    return doubt


async def forget(user: dict[str, Any], doubt_id: str) -> None:
    async with transaction() as conn:
        if not await repo.forget(conn, user["id"], doubt_id):
            raise not_found("doubt")


async def voice(user: dict[str, Any], doubt_id: str) -> bytes:
    doubt = await one(user, doubt_id)
    try:
        return await tts.speak(_caller(user), doubt["answer"], spoken_language(doubt["answer"], user["speak_lang"]), VOICE_CHARS)
    except AppError as e:
        raise _plainly(e) from None
