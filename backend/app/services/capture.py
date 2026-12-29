"""From page photos to checked ideas.

There is no background worker. The upload starts the job, and each status poll moves it one step under a
lease. All progress is in Postgres, so a closed tab or a killed function resumes where it stopped.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
from collections.abc import Sequence
from dataclasses import asdict
from typing import Any

from app.agents import archivist
from app.db.pool import transaction
from app.db.repos import capture as repo
from app.db.repos import users
from app.errors import AppError, not_found
from app.sarvam import docai
from app.sarvam.gateway import Caller
from app.services import uploads
from app.services.auth import new_id

log = logging.getLogger("cogni.capture")

MAX_PAGES = 6
CAN_ADD_PAGES = frozenset({"logged", "retelling", "sealing"})  # sealing: a reader who spoke first can still ask for a check
LEASE_SECONDS = 280  # must outlast the Archivist's time limit plus one slow call; functions stop at 300
SUBMIT_GRACE_SECONDS = 90  # after this, an upload with no job id was interrupted
GIVE_UP_SECONDS = 600
MAX_ATTEMPTS = 2

_NOTES = {
    "nothing_for_question": "Nothing here for your question. You can skim these pages.",
    "nothing_found": "I didn't find an idea I could prove with a quote. Your own words still count.",
    "unreadable": "I couldn't read those pages. You can still say what stayed with you.",
    "ai_paused": "AI checks are paused. Logging still works.",
    "ai_failed": "The page check didn't finish. You can still say what stayed with you.",
}
_RETELL_NOTES = {
    "speech_failed": "I couldn't write down your recording. It's saved: try again, or type instead.",
    "no_speech": "I didn't hear any words. Record again, or type instead.",
    "not_judged": "I couldn't check your retelling this time. Your words are saved.",
    "ai_paused": "AI checks are paused. You can type, and logging still works.",
}


def _caller(user: dict[str, Any], session_id: str) -> Caller:
    return Caller(user["id"], user["is_demo"], session_id)


def _view(s: dict[str, Any], pages: Sequence[dict[str, Any]]) -> dict[str, Any]:
    if s["state"] == "capturing":
        waiting = [p for p in pages if p["status"] in ("uploaded", "parsing")]
        step = "reading_pages" if waiting else "finding_ideas"
        slow = max((p["age_seconds"] for p in waiting), default=0) > 45
        message = "Finding the ideas worth keeping." if not waiting else "Still reading your pages." if slow else "Reading your pages."
    elif s["state"] == "judging":
        step, message = ("judging", "Comparing your words with the page.") if s["has_retelling"] else ("transcribing", "Writing down what you said.")
    elif s["state"] == "sealed":
        step, message = "sealed", "Sealed."
    elif s["retell_note"]:
        step, message = "no_verdicts" if s["state"] == "sealing" else "say_again", _RETELL_NOTES[s["retell_note"]]
    elif s["ideas_count"]:
        step, message = "done", f"Found {s['ideas_count']} idea{'s' if s['ideas_count'] != 1 else ''}, each with a quote from your pages."
    elif s["capture_note"]:
        step = "done" if s["capture_note"] in ("nothing_for_question", "nothing_found") else "no_source"
        message = _NOTES[s["capture_note"]]
    else:
        step, message = "idle", "Pages saved. Add photos if you want your retelling checked."
    return {"state": s["state"], "step": step, "progress_msg": message, "ideas_count": s["ideas_count"],
            "rejected_count": s["rejected_count"], "retake_request": s["retake_request"],
            "retold": s["retold"], "clips": s["clips"]}


async def view(user: dict[str, Any], session_id: str) -> dict[str, Any]:
    async with transaction() as conn:
        s = await repo.session(conn, user["id"], session_id)
        if s is None:
            raise not_found("session")
        return _view(s, await repo.pages(conn, user["id"], session_id))


async def upload(user: dict[str, Any], session_id: str, files: list[bytes], page_nos: list[int], pdf_pages: list[int] | None) -> dict[str, Any]:
    if not 1 <= len(page_nos) <= MAX_PAGES or len(set(page_nos)) != len(page_nos):
        raise AppError(422, "bad_page_numbers", f"Give 1 to {MAX_PAGES} different page numbers.")
    kinds = uploads.check(files, {"jpeg", "png", "pdf"})
    is_pdf = kinds[0] == "pdf"
    if is_pdf and len(files) != 1:
        raise AppError(422, "mixed_upload", "Send photos or one PDF, not both.")
    if not is_pdf and ("pdf" in kinds or len(files) != len(page_nos) or pdf_pages):
        raise AppError(422, "page_count_mismatch", "Give one page number for each photo.")
    if is_pdf:
        await asyncio.to_thread(uploads.pdf_pages, files[0], pdf_pages, len(page_nos))  # refuse bad files before saving anything
        whole = hashlib.sha256(files[0]).hexdigest()
        hashes = [hashlib.sha256(f"{whole}:{n}".encode()).hexdigest() for n in pdf_pages or range(1, len(page_nos) + 1)]
        images: list[bytes] = []
    else:
        images = list(await asyncio.gather(*(asyncio.to_thread(uploads.clean_image, f) for f in files)))
        hashes = [hashlib.sha256(f).hexdigest() for f in files]

    uid = user["id"]
    async with transaction() as conn:
        s = await repo.session(conn, uid, session_id, lock=True)
        if s is None:
            raise not_found("session")
        existing = await repo.pages(conn, uid, session_id)
        if s["state"] == "capturing" and set(hashes) <= {p["sha256"] for p in existing}:
            return _view(s, existing)  # the same upload sent twice
        if s["state"] not in CAN_ADD_PAGES:
            raise AppError(409, "session_wrong_state", "Pages can't be added right now.")
        if any(not s["page_from"] <= n <= s["page_to"] for n in page_nos):
            raise AppError(422, "page_outside_session", f"You logged pages {s['page_from']} to {s['page_to']}. Use page numbers in that range.")
        retake = s["retake_request"]
        if retake and retake["page_no"] in page_nos:  # the new photo replaces the old one
            replaced = [p["id"] for p in existing if p["page_no"] == retake["page_no"]]
            await repo.delete_pages(conn, uid, replaced)
            existing = [p for p in existing if p["id"] not in replaced]
        read = {p["page_no"] for p in existing if p["status"] != "failed"}
        if read & set(page_nos):
            raise AppError(409, "page_already_read", f"Page {min(read & set(page_nos))} is already read.")
        if len(read) + len(page_nos) > MAX_PAGES:
            raise AppError(422, "too_many_pages", f"Up to {MAX_PAGES} pages can be checked per session.")
        known = await repo.cached(conn, uid, hashes, s["book_lang"])
        missing = [i for i, h in enumerate(hashes) if h not in known]
        rows = [{"id": new_id(), "page_no": n, "sha256": h, "position": missing.index(i) + 1 if i in missing else None,
                 "status": "uploaded" if i in missing else "parsed", "ocr_text": known.get(h)} for i, (n, h) in enumerate(zip(page_nos, hashes, strict=True))]
        await repo.add_pages(conn, uid, session_id, rows)
        ids = [rows[i]["id"] for i in missing]
        await repo.begin_attempt(conn, uid, ids)
        assert await repo.update_session(conn, uid, session_id, s["version"], state="capturing", capture_note=None, retake_request=None, extract_attempts=0)

    if missing:
        if is_pdf:
            chosen = pdf_pages or list(range(1, len(page_nos) + 1))
            pdf = await asyncio.to_thread(uploads.pdf_pages, files[0], [chosen[i] for i in missing], len(missing))
        else:
            pdf = await asyncio.to_thread(uploads.images_to_pdf, [images[i] for i in missing])
        path = await _keep_copy(uid, ids, pdf)
        try:
            await _submit(user, session_id, ids, pdf, s["book_lang"], attempt=1)
        except AppError:
            # The reader still has the photos and sees the error, so undo everything and let them retry.
            async with transaction() as conn:
                await repo.delete_pages(conn, uid, [r["id"] for r in rows])
                now = await repo.session(conn, uid, session_id, lock=True)
                assert now is not None
                await repo.update_session(conn, uid, session_id, now["version"], state=s["state"], retake_request=retake, capture_note=s["capture_note"])
            if path:
                await _drop_file(path)
            raise
    return await view(user, session_id)


async def _keep_copy(user_id: str, ids: Sequence[str], pdf: bytes) -> str | None:
    """Keep the pages until they are read, so a failed job can be retried without asking for new photos."""
    if not uploads.storage_configured():
        log.warning("blob storage is not configured: a failed parse cannot be retried")
        return None
    try:
        path = await uploads.store(pdf, "pdf", "application/pdf")
    except Exception as e:  # noqa: BLE001 - reading the pages matters more than the spare copy
        log.warning("blob put failed: %s", type(e).__name__)
        return None
    async with transaction() as conn:
        await repo.set_path(conn, user_id, ids, path)
    return path


async def _drop_file(path: str) -> bool:
    try:
        await uploads.discard(path)
    except Exception as e:  # noqa: BLE001 - the path stays saved, so sweep() tries again
        log.warning("blob delete failed: %s", type(e).__name__)
        return False
    return True


async def _submit(user: dict[str, Any], session_id: str, ids: Sequence[str], pdf: bytes, lang: str, attempt: int) -> None:
    # The same pages and attempt always give the same key, so repeating after a crash returns the first job.
    key = hashlib.sha256(f"{','.join(sorted(ids))}:{attempt}".encode()).hexdigest()
    job_id = await docai.submit(_caller(user, session_id), pdf, len(ids), lang, key)
    async with transaction() as conn:
        await repo.set_job(conn, user["id"], ids, job_id)


async def advance(user: dict[str, Any], session_id: str) -> dict[str, Any]:
    """Do at most one step of work, then report. Safe to call at any time, from several tabs at once."""
    uid = user["id"]
    async with transaction() as conn:
        s = await repo.session(conn, uid, session_id)
        if s is None:
            raise not_found("session")
        pages = await repo.pages(conn, uid, session_id)
        if s["state"] != "capturing" or s["leased"]:
            return _view(s, pages)
        waiting = [p for p in pages if p["status"] in ("uploaded", "parsing")]
        unsent = [p for p in waiting if p["status"] == "uploaded"]
        if unsent and unsent[0]["age_seconds"] < SUBMIT_GRACE_SECONDS and unsent[0]["attempts"] == 1:
            return _view(s, pages)  # the upload request is still running
        if not await repo.take_lease(conn, uid, session_id, s["version"], LEASE_SECONDS):
            return _view(s, pages)
        s["version"] += 1
    try:
        if unsent:
            await _resubmit(user, s, unsent)
        elif waiting:
            await _read(user, s, waiting)
        else:
            await _extract(user, s, [p for p in pages if p["status"] == "parsed" and not p["extracted"]])
    except AppError as e:
        log.warning("capture step failed: %s", e.code)
        await _step_failed(user, s, e)
    finally:
        async with transaction() as conn:  # does nothing if the step already moved the version on
            await repo.update_session(conn, uid, session_id, s["version"])
    return await view(user, session_id)


async def _step_failed(user: dict[str, Any], s: dict[str, Any], e: AppError) -> None:
    if e.status == 402:
        await _without_source(user, s, "ai_paused")
        return
    attempts = s["extract_attempts"] + 1
    if attempts >= MAX_ATTEMPTS and not e.retryable or attempts >= MAX_ATTEMPTS * 2:
        await _without_source(user, s, "ai_failed")
        return
    async with transaction() as conn:
        await repo.update_session(conn, user["id"], s["id"], s["version"], extract_attempts=attempts)


async def _without_source(user: dict[str, Any], s: dict[str, Any], note: str, retake: dict[str, Any] | None = None) -> None:
    """Carry on without the pages. The reader is never blocked by a failed check."""
    async with transaction() as conn:
        pages = [p for p in await repo.pages(conn, user["id"], s["id"]) if p["status"] in ("uploaded", "parsing") or not p["extracted"]]
        state = _after(s) if s["ideas_count"] else "sealing" if s["has_retelling"] else "judging" if s["retold"] else "logged"
        if not await repo.update_session(conn, user["id"], s["id"], s["version"], state=state, capture_note=note, retake_request=retake):
            return
        await repo.mark_failed(conn, user["id"], [p["id"] for p in pages])
    await drop_copies(user["id"], pages)


def _after(s: dict[str, Any]) -> str:
    return "judging" if s["retold"] or s["has_retelling"] else "retelling"


async def drop_copies(user_id: str, pages: Sequence[dict[str, Any]]) -> None:
    for path in {p["path"] for p in pages if p["path"]}:
        if await _drop_file(path):
            async with transaction() as conn:
                await repo.set_path(conn, user_id, [p["id"] for p in pages if p["path"] == path], None)


async def _resubmit(user: dict[str, Any], s: dict[str, Any], pages: Sequence[dict[str, Any]]) -> None:
    """Send pages again from the stored copy: after an interrupted upload (same key) or a failed job (new key)."""
    path = pages[0]["path"]
    if not path:
        await _without_source(user, s, "unreadable")
        return
    try:
        pdf = await uploads.fetch(path)
    except Exception as e:  # noqa: BLE001
        log.warning("blob get failed: %s", type(e).__name__)
        raise AppError(503, "storage_unavailable", "Couldn't fetch your pages. Trying again.", True) from None
    await _submit(user, s["id"], [p["id"] for p in pages], pdf, s["book_lang"], pages[0]["attempts"])


async def _read(user: dict[str, Any], s: dict[str, Any], pages: Sequence[dict[str, Any]]) -> None:
    uid, caller, job_id = user["id"], _caller(user, s["id"]), pages[0]["remote_job_id"]
    job = await docai.status(caller, job_id)
    ids = [p["id"] for p in pages]
    if job.failed or (not job.finished and pages[0]["age_seconds"] > GIVE_UP_SECONDS):
        log.warning("parse job failed: %s", job.error_code or "too slow")
        if job.failed and pages[0]["attempts"] < MAX_ATTEMPTS and pages[0]["path"]:
            async with transaction() as conn:
                await repo.begin_attempt(conn, uid, ids)  # the next poll sends it again
        else:
            await _without_source(user, s, "unreadable")
        return
    if not job.finished:
        return
    texts = await docai.page_texts(caller, job_id)
    empty = [p for p in pages if not texts.get(p["position"], "").strip()]
    async with transaction() as conn:
        for p in pages:
            text = texts.get(p["position"], "").strip()
            await repo.set_text(conn, uid, p["id"], text or None)
            if text:
                await repo.cache(conn, uid, p["sha256"], s["book_lang"], text)
        everything = await repo.pages(conn, uid, s["id"])
        if empty:
            s["retake_request"] = {"page_no": empty[0]["page_no"], "reason": "no_text"}
        if await repo.update_session(conn, uid, s["id"], s["version"], retake_request=s["retake_request"]):
            s["version"] += 1
    await drop_copies(uid, pages)
    if len(empty) == len(pages) and not any(p["status"] == "parsed" and not p["extracted"] for p in everything):
        await _without_source(user, s, "unreadable", s["retake_request"])


async def _extract(user: dict[str, Any], s: dict[str, Any], pages: Sequence[dict[str, Any]]) -> None:
    uid = user["id"]
    if not pages:
        await _without_source(user, s, "unreadable", s["retake_request"])
        return
    async with transaction() as conn:
        terms = await repo.book_terms(conn, uid, s["book_id"])
        checked = sum(p["extracted"] for p in await repo.pages(conn, uid, s["id"]))
        known = await repo.idea_texts(conn, uid, s["id"])
    ctx = archivist.Context(_caller(user, s["id"]), {p["page_no"]: p["ocr_text"] for p in pages}, s["lens"], s["hunt_question"], terms,
                            can_ask_retake=s["retake_request"] is None, known=known)
    try:
        await archivist.extract(ctx, s["book_title"])
    except AppError as e:
        ctx.trace.add("archivist", 0, None, f"stopped: {e.code}")
        if not ctx.accepted:  # otherwise keep what was already checked
            async with transaction() as conn:
                await repo.add_traces(conn, s["id"], ctx.trace.steps)
            raise
    note = None if ctx.accepted or known else "nothing_for_question" if s["lens"] == "hunt" else "nothing_found"
    async with transaction() as conn:
        if not await repo.update_session(
                conn, uid, s["id"], s["version"], state=_after(s), capture_note=note, verified_pages=checked + len(pages), keyterms=archivist.merge_terms(s["keyterms"], ctx.keyterms),
                rejected_count=s["rejected_count"] + ctx.rejected_count, retake_request=ctx.retake or s["retake_request"]):
            return  # someone else finished first; keep their result
        await repo.add_ideas(conn, uid, s["book_id"], s["id"], [{"id": new_id(), **asdict(i)} for i in ctx.accepted])
        await repo.mark_extracted(conn, uid, [p["id"] for p in pages])
        await repo.add_traces(conn, s["id"], ctx.trace.steps)


async def clean_up() -> None:
    """What the schedule does after its calls, so nothing outlives its promise because nobody happened to visit. Never costs anyone their call."""
    try:
        await sweep()
        async with transaction() as conn:
            await users.delete_expired(conn)  # after the sweep: an account waits until its files are gone
    except Exception as e:  # noqa: BLE001 - the next run tries again
        log.error("cleaning up failed: %s", type(e).__name__)


async def sweep() -> None:
    """Delete stored pages, page text and cached text past their 24 hours, for everyone."""
    async with transaction() as conn:
        await repo.purge_text(conn)
        paths = await repo.expired_files(conn)
    for path in paths:
        if await _drop_file(path):
            async with transaction() as conn:
                await repo.forget_file(conn, path)
