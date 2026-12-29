"""Check my memory: retell, judge, show every result, finish. Axo has no part in it; that is `talks.py`.

Like page capture, nothing runs in the background. Each status poll does at most one step under a lease, and
everything it learns is saved, so any poll from any tab can carry on from there.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from typing import Any

from app.agents import examiner, spark
from app.clock import utcnow
from app.db.pool import transaction
from app.db.repos import capture as sessions
from app.db.repos import books, memory, reading, retell, works
from app.domain import evidence
from app.domain.sittings import PAGES_PER_SITTING, sitting_at
from app.domain.text import spoken_language
from app.errors import AppError, not_found
from app.sarvam import prism, stt, translate
from app.sarvam.gateway import Caller
from app.services import capture, hooks, library, uploads
from app.services.auth import new_id

log = logging.getLogger("cogni.loop")

KEYTERM_WAIT_SECONDS = 45  # after this, transcribe without the book's terms
AUDIO_CLAIM_SECONDS = 150  # three attempts of 45 s plus waiting
LEASE_SECONDS = 120
CREDIT = {"recalled": 2, "recalled_after_cue": 2, "partial": 1}  # how much a verdict gives the reader
MAX_JUDGE_ATTEMPTS = 2
MAX_CHUNKS = 12
OWN_WORDS_CHARS = 600
CAN_RETELL = frozenset({"logged", "capturing", "retelling"})


def _caller(user: dict[str, Any], session_id: str) -> Caller:
    return Caller(user["id"], user["is_demo"], session_id)


async def _load(user: dict[str, Any], session_id: str) -> dict[str, Any]:
    async with transaction() as conn:
        s = await sessions.session(conn, user["id"], session_id)
    if s is None:
        raise not_found("session")
    return s


@asynccontextmanager
async def _locked(user: dict[str, Any], session_id: str) -> AsyncIterator[tuple[Any, dict[str, Any]]]:
    """One transaction with the session row locked. Never call another service inside."""
    async with transaction() as conn:
        s = await sessions.session(conn, user["id"], session_id, lock=True)
        if s is None:
            raise not_found("session")
        yield conn, s


@asynccontextmanager
async def _lease(user: dict[str, Any], s: dict[str, Any]) -> AsyncIterator[bool]:
    """Hold the session while calling Sarvam. Yields False if someone else has it or it has moved on."""
    async with transaction() as conn:
        held = await sessions.take_lease(conn, user["id"], s["id"], s["version"], LEASE_SECONDS)
    if not held:
        yield False
        return
    s["version"] += 1
    try:
        yield True
    finally:
        async with transaction() as conn:  # does nothing if the step already moved the version on
            await sessions.update_session(conn, user["id"], s["id"], s["version"])


# Retelling

async def add_audio(user: dict[str, Any], session_id: str, seq: int, data: bytes) -> None:
    uploads.check([data], uploads.AUDIO)
    async with _locked(user, session_id) as (conn, s):
        if s["state"] not in CAN_RETELL or s["retold"]:
            raise AppError(409, "session_wrong_state", "This retelling is already finished.")
        await retell.save_chunk(conn, user["id"], session_id, seq, data)


async def finish_retelling(user: dict[str, Any], session_id: str, text: str | None, chunks: int | None) -> dict[str, Any]:
    uid, now = user["id"], await _load(user, session_id)
    if now["library_slug"] and now["state"] == "logged":
        try:
            await begin(user, session_id, True)
        except AppError as e:
            if e.status != 402:
                raise  # and otherwise their words are kept, even if nothing can be checked today
    async with _locked(user, session_id) as (conn, s):
        if s["retold"] and text and any(u["seq"] == 0 and u["text"] != text for u in await retell.utterances(conn, uid, session_id)):
            raise AppError(409, "already_told", "You've already told this part, perhaps in another tab. Reload to see how that went. To change it, choose Fix my words there.")
        if not s["retold"]:  # otherwise a double tap
            if s["state"] not in CAN_RETELL:
                raise AppError(409, "session_wrong_state", "This retelling is already finished.")
            if text:
                await retell.delete_audio(conn, uid, session_id)
                await retell.add_utterance(conn, uid, session_id, 0, "reader", text, "typed", lang=spoken_language(text, user["speak_lang"]))
            else:
                missing = set(range(chunks or 0)) - await retell.chunk_numbers(conn, uid, session_id)
                if missing or not chunks:
                    raise AppError(409, "audio_missing", "Part of your recording didn't arrive. Send it again.", True)
                await retell.delete_audio(conn, uid, session_id, from_seq=chunks)
            await retell.mark_retold(conn, uid, session_id, True)
            if s["state"] != "capturing":
                await sessions.update_session(conn, uid, session_id, s["version"], state="sealing" if text and not s["ideas_count"] else "judging")
    return await capture.view(user, session_id)


async def fix_transcript(user: dict[str, Any], session_id: str, text: str) -> dict[str, Any]:
    """The reader corrects what we heard, and the report is made again."""
    async with _locked(user, session_id) as (conn, s):
        if s["state"] != "sealing" or not s["has_retelling"] or s["leased"]:
            raise AppError(409, "session_wrong_state", "The transcript can't be changed now.")
        await retell.add_utterance(conn, user["id"], session_id, 0, "reader", text, "typed", lang=spoken_language(text, user["speak_lang"]))
        await sessions.update_session(conn, user["id"], session_id, s["version"], judge_attempts=0, retell_note=None,
                                      state="judging" if s["ideas_count"] else "sealing")
    return await capture.view(user, session_id)


# One step per poll

async def advance(user: dict[str, Any], session_id: str) -> dict[str, Any]:
    s = await _load(user, session_id)
    state = s["state"]
    if s["retold"] and s["clips"] and (state != "capturing" or s["retold_seconds"] > KEYTERM_WAIT_SECONDS):
        await _transcribe(user, s)
    elif state == "capturing":
        return await capture.advance(user, session_id)
    elif s["leased"]:
        pass
    elif s["retold"] and state in ("logged", "retelling"):  # the retelling ended while the pages were being saved
        await _move(user, s, state="judging")
    elif state == "judging":
        async with _lease(user, s) as held:
            if held:
                await _judge(user, s)
    return await capture.view(user, session_id)


async def _move(user: dict[str, Any], s: dict[str, Any], **changes: Any) -> None:
    async with transaction() as conn:
        await sessions.update_session(conn, user["id"], s["id"], s["version"], **changes)


async def _transcribe(user: dict[str, Any], s: dict[str, Any]) -> None:
    uid, sid = user["id"], s["id"]
    async with transaction() as conn:
        clips = await retell.claim_audio(conn, uid, sid, AUDIO_CLAIM_SECONDS)
    if not clips:
        return
    try:
        heard = await asyncio.gather(*(stt.transcribe(_caller(user, sid), c, uploads.sniff(c) or "wav", s["keyterms"]) for c in clips))
    except AppError as e:
        log.warning("transcription failed: %s", e.code)
        async with transaction() as conn:  # the recording stays, so the reader can retry without speaking again
            await retell.release_audio(conn, uid, sid)
            await retell.mark_retold(conn, uid, sid, False, "ai_paused" if e.status == 402 else "speech_failed")
        return
    text = " ".join(h.text for h in heard if h.text)
    async with transaction() as conn:
        if not await retell.delete_audio(conn, uid, sid):
            return  # sealed or replaced meanwhile
        if text:
            await retell.add_utterance(conn, uid, sid, 0, "reader", text, "voice", lang=next((h.lang for h in heard if h.lang), None))
            await sessions.add_traces(conn, sid, [("listener", 0, None, f"wrote down {len(clips)} recording{'s' * (len(clips) != 1)}, listening for {len(s['keyterms'])} terms from the book")])
        else:
            await retell.mark_retold(conn, uid, sid, False, "no_speech")


async def _judge(user: dict[str, Any], s: dict[str, Any]) -> None:
    uid, sid, now = user["id"], s["id"], utcnow()
    async with transaction() as conn:
        ideas = await retell.page_ideas(conn, uid, sid)
        said = await retell.utterances(conn, uid, sid)
    if not said:  # the recording was deleted before anyone came back to have it written down
        async with transaction() as conn:
            await retell.mark_retold(conn, uid, sid, False, "no_speech")
        return
    if not ideas:
        await _move(user, s, state="sealing")
        return
    try:
        findings, local = await asyncio.gather(
            examiner.examine(_caller(user, sid), book_title=s["book_title"], lens=s["lens"], retelling=said[0]["text"], ideas=ideas),
            _in_readers_language(user, sid, s["book_title"], ideas))
    except AppError as e:
        log.warning("judging failed: %s", e.code)
        if e.status == 402 or s["judge_attempts"] + 1 >= MAX_JUDGE_ATTEMPTS:
            await _move(user, s, state="sealing", retell_note="ai_paused" if e.status == 402 else "not_judged")
        else:
            await _move(user, s, judge_attempts=s["judge_attempts"] + 1)
        return
    importance = {i["id"]: i["importance"] for i in ideas}
    judged = {f.idea_id: f.judgement.label for f in findings}
    async with transaction() as conn:
        if not await sessions.update_session(conn, uid, sid, s["version"], state="sealing"):
            return
        await retell.set_local_texts(conn, uid, local)
        # The reader has the last word about what they said. Only new words that say more than their own verdict are judged afresh.
        theirs = {i: v for i, v in (await retell.corrected(conn, uid, sid)).items()
                  if (v["excerpt"] and v["excerpt"] in said[0]["text"]) or CREDIT.get(judged.get(i, ""), 0) <= CREDIT.get(v["label"], 0)}
        for f in findings:
            if f.idea_id in theirs:
                await retell.set_excerpt(conn, uid, theirs[f.idea_id]["id"], f.excerpt)
        findings = [f for f in findings if f.idea_id not in theirs]
        for f in findings:
            label = f.judgement.label
            await retell.set_verdict(conn, uid, sid, f.idea_id, label, "initial", probabilities=f.probabilities, threshold=f.judgement.threshold,
                                     excerpt=f.excerpt, note=f.note)
            await memory.add_event(conn, f.idea_id, label, evidence.rating(label), f"judge:{sid}:{f.idea_id}:{s['version']}", at=now, session_id=sid,
                                   previous=await memory.last_event(conn, f.idea_id, sid), probabilities=f.probabilities, threshold=f.judgement.threshold,
                                   model=prism.MODEL)
        for wanted in (True, False):
            await retell.set_queue(conn, uid, [f.idea_id for f in findings if evidence.should_queue(importance[f.idea_id], f.judgement.label) is wanted], wanted)
        await memory.rebuild(conn, uid, user["scheduler"], [f.idea_id for f in findings])
        counts = {label: n for label in evidence.TAU | {"unsure": 0} if (n := sum(f.judgement.label == label for f in findings))}
        await sessions.add_traces(conn, sid, [("examiner", 1, "judge", f"{len(findings)} ideas: " + ", ".join(f"{n} {label}" for label, n in counts.items()))])


async def _in_readers_language(user: dict[str, Any], session_id: str, book_title: str, ideas: Sequence[dict[str, Any]]) -> dict[str, str]:
    """A missing translation is not worth stopping for: the English is still there."""
    if user["speak_lang"] == "en-IN":
        return {}
    todo = [i for i in ideas if not i["text_local"]]
    return {i["id"]: t for i, t in zip(todo, await translate.ideas(_caller(user, session_id), book_title, todo, user["speak_lang"]), strict=True) if t}


async def listen(user: dict[str, Any], data: bytes, session_id: str | None) -> dict[str, Any]:
    """Turn one short clip into text that the reader can correct before sending it anywhere."""
    kind = uploads.check([data], uploads.AUDIO)[0]
    terms: list[str] = (await _load(user, session_id))["keyterms"] if session_id else []
    heard = await stt.transcribe(Caller(user["id"], user["is_demo"], session_id), data, kind, terms)
    if not heard.text:
        raise AppError(422, "no_speech", "I didn't hear any words. Try again, or type it.")
    return {"text": heard.text, "lang": heard.lang}


# The report

async def report(user: dict[str, Any], session_id: str) -> dict[str, Any]:
    async with transaction() as conn:
        s = await sessions.session(conn, user["id"], session_id)
        if s is None:
            raise not_found("session")
        said = await retell.utterances(conn, user["id"], session_id)
        items = await retell.verdicts(conn, user["id"], session_id)
        link = await retell.spark(conn, user["id"], session_id) if s["state"] == "sealed" else None
        place = await _library(conn, s)
    answers = {u["seq"]: u["text"] for u in said if u["role"] == "reader"}
    return {
        **{k: s[k] for k in ("id", "state", "book_id", "book_title", "page_from", "page_to", "verified_pages", "takeaway", "action_line", "open_question", "hunt_question")},
        "logged_pages": s["page_to"] - s["page_from"] + 1,
        "transcript": answers.get(0),
        "items": [{**{k: i[k] for k in ("verdict_id", "idea_id", "label", "source", "excerpt", "note", "text", "text_local", "quote", "page_no")},
                   "core": i["importance"] == 3} for i in items],
        # Until 27 December 2026 a check also asked questions. Those stay readable.
        "questions": [{"question": u["text"], "answer": answers.get(u["seq"] + 1)} for u in said if u["role"] == "student"],
        "spark": link,
        "library": place,
    }


async def override(user: dict[str, Any], verdict_id: str, label: str, note: str | None) -> dict[str, Any]:
    uid = user["id"]
    async with transaction() as conn:
        v = await retell.verdict(conn, uid, verdict_id)
        if v is None:
            raise not_found("verdict")
        sid, idea = v["session_id"], v["idea_id"]
        if v["is_current"]:  # otherwise a double tap
            await retell.set_verdict(conn, uid, sid, idea, label, "override", excerpt=v["excerpt"], override_note=note)
            await memory.add_event(conn, idea, label, evidence.rating(label), f"override:{verdict_id}", at=utcnow(), session_id=sid,
                                   previous=await memory.last_event(conn, idea, sid), note=note)
            await retell.set_queue(conn, uid, [idea], evidence.should_queue(v["importance"], label))
            await memory.rebuild(conn, uid, user["scheduler"], [idea])
    return await report(user, sid)


async def trace(user: dict[str, Any], session_id: str) -> dict[str, Any]:
    s = await _load(user, session_id)
    async with transaction() as conn:
        steps, calls = await retell.trace(conn, user["id"], session_id)
        items = await retell.verdicts(conn, user["id"], session_id)
    return {"steps": steps, "calls": calls, "total_inr": sum(c["est_inr"] for c in calls), "rejected_count": s["rejected_count"], "keyterms": s["keyterms"],
            "verdicts": [{k: i[k] for k in ("text", "label", "source", "probabilities", "threshold")} for i in items]}


# Before and after


async def begin(user: dict[str, Any], session_id: str, wanted: bool) -> dict[str, Any]:
    """The reader chose to check these pages, or chose something else. Only a wanted check gets its ideas ready and is waited for on Home."""
    s = await _load(user, session_id)
    if wanted and s["library_slug"] and s["state"] == "logged":  # nothing is attached yet
        await library.ready_to_check(user, s["library_slug"], sitting_at(s["page_to"]))
        async with _locked(user, session_id) as (conn, now):
            if now["state"] == "logged":  # otherwise a double tap
                await library.attach(conn, user, now)
    async with _locked(user, session_id) as (conn, now):
        if now["checking"] != wanted:
            await sessions.update_session(conn, user["id"], session_id, now["version"], checking=wanted)
    return await capture.view(user, session_id)


async def after(user: dict[str, Any], session_id: str) -> dict[str, Any]:
    """The end of a reading: where the reader is, and the answer to what they were asked before it. Nothing about how well they remembered."""
    async with transaction() as conn:
        s = await sessions.session(conn, user["id"], session_id)
        if s is None:
            raise not_found("session")
        read = await _parts_read(conn, user, s)
        return {**{k: s[k] for k in ("id", "book_id", "book_title", "page_from", "page_to", "state")}, "library": await _library(conn, s),
                "skipped": _skipped(s, read) and s["state"] == "logged" and not s["checking"],
                "answered": await hooks.answered(conn, user["id"], s["book_id"], s["page_from"], s["page_to"]) if s["library_slug"] else None,
                "finished": await reading.whole_book(conn, user["id"], s["book_id"]) if len(read) * PAGES_PER_SITTING >= (s["total_pages"] or 0) > 0 and s["page_to"] >= s["total_pages"] else None}


async def _parts_read(conn: Any, user: dict[str, Any], s: dict[str, Any]) -> set[int]:
    return {sitting_at(r["page_to"]) for r in await reading.ranges(conn, user["id"], s["book_id"])} if s["library_slug"] else set()


def _skipped(s: dict[str, Any], read: set[int]) -> bool:
    """They jumped to this part, past at least one they haven't read. Perhaps only to look."""
    return bool(s["library_slug"]) and (n := sitting_at(s["page_to"])) > 1 and n - 1 not in read


async def undo(user: dict[str, Any], session_id: str) -> None:
    """The wrong pages were logged. Only before anything was made of them: after that, they are part of what the reader said."""
    async with _locked(user, session_id) as (conn, s):
        looked = _skipped(s, await _parts_read(conn, user, s)) and not s["checking"]
        if s["state"] != "logged" or s["clips"] or (s["library_slug"] and not looked):  # a part read here is read, unless they only looked ahead
            raise AppError(409, "already_used", "These pages can't be taken back any more.")
        await reading.remove(conn, user["id"], session_id)
        if looked and s["page_to"] >= s["total_pages"]:
            await books.update(conn, user["id"], s["book_id"], {"status": "reading"})  # closing the last part had finished it


async def answer_action(user: dict[str, Any], session_id: str, done: bool) -> None:
    async with transaction() as conn:
        if not await reading.set_action_done(conn, user["id"], session_id, done):
            raise not_found("session")


async def _library(conn: Any, s: dict[str, Any]) -> dict[str, Any] | None:
    if not s["library_slug"]:
        return None
    part = await works.part(conn, s["library_slug"], sitting_at(s["page_to"]))
    return {"slug": s["library_slug"], "sitting": sitting_at(s["page_to"]), "sittings": sitting_at(s["total_pages"]),
            "place": {k: part[k] for k in ("chapter", "chapter_part", "chapter_parts")} if part else None}


async def close(user: dict[str, Any], session_id: str, action_line: str | None, open_question: str | None) -> dict[str, Any]:
    """Finish the check. Works at any point and with Sarvam down."""
    uid, s = user["id"], await _load(user, session_id)
    if s["state"] == "sealed":
        return await report(user, session_id)
    async with transaction() as conn:
        ideas = await retell.page_ideas(conn, uid, session_id)
        pages = await sessions.pages(conn, uid, session_id)
        said = await retell.utterances(conn, uid, session_id)
    async with _locked(user, session_id) as (conn, current):
        twice = current["state"] == "sealed"
        if not twice:
            await sessions.update_session(conn, uid, session_id, current["version"], state="sealed", action_line=action_line, open_question=open_question, sealed_at=utcnow())
            await retell.delete_audio(conn, uid, session_id)
            await sessions.purge_session_text(conn, uid, session_id)
            if not ideas and said:  # no pages to check against, so their own words are what comes back
                await sessions.add_own_words(conn, uid, s["book_id"], session_id, new_id(), said[0]["text"][:OWN_WORDS_CHARS],
                                             f"What did you say about pages {s['page_from']} to {s['page_to']} of {s['book_title']}?")
            await memory.rebuild(conn, uid, user["scheduler"])
            elsewhere = await retell.kept_elsewhere(conn, uid, s["book_id"], spark.MAX_IDEAS)
    if twice:
        return await report(user, session_id)
    await capture.drop_copies(uid, pages)
    if link := await spark.find(_caller(user, session_id), ideas, elsewhere):
        async with transaction() as conn:
            await retell.set_spark(conn, uid, session_id, link)
    return await report(user, session_id)
