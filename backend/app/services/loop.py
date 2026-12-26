"""The reading session after the pages are logged: retell, judge, answer the student, seal.

Like page capture, nothing runs in the background. Each status poll does at most one step under a lease, and
everything it learns is saved, so any poll from any tab can carry on from there.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from typing import Any

from rapidfuzz import fuzz

from app.agents import examiner, recap, spark, student
from app.clock import utcnow
from app.db.pool import transaction
from app.db.repos import capture as sessions
from app.db.repos import memory, retell
from app.domain import evidence, seal
from app.domain.leak import GENERIC_CUE, GENERIC_QUESTION, SEMANTIC_LEAK, names_an_answer
from app.domain.sittings import sitting_at
from app.domain.text import normalise, spoken_language
from app.errors import AppError, not_found
from app.sarvam import prism, stt, translate, tts
from app.sarvam.gateway import Caller
from app.services import capture, uploads
from app.services.auth import new_id

log = logging.getLogger("cogni.loop")

KEYTERM_WAIT_SECONDS = 45  # after this, transcribe without the book's terms
AUDIO_CLAIM_SECONDS = 150  # three attempts of 45 s plus waiting
LEASE_SECONDS = 120
MAX_JUDGE_ATTEMPTS = 2
MAX_CHUNKS = 12
CAN_RETELL = frozenset({"logged", "capturing", "retelling"})
KEPT = frozenset({"recalled", "recalled_after_cue"})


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
    uid = user["id"]
    async with _locked(user, session_id) as (conn, s):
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
    """The reader corrects what we heard, and the report is made again. Not after answering the student."""
    async with _locked(user, session_id) as (conn, s):
        if s["state"] not in ("probing", "sealing") or not s["has_retelling"] or s["answered"] or s["leased"]:
            raise AppError(409, "session_wrong_state", "The transcript can't be changed now.")
        await retell.add_utterance(conn, user["id"], session_id, 0, "reader", text, "typed", lang=spoken_language(text, user["speak_lang"]))
        await retell.forget_dialogue(conn, user["id"], session_id)
        await sessions.update_session(conn, user["id"], session_id, s["version"], probe_ideas=[], judge_attempts=0, retell_note=None,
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
    elif state == "probing" and s["asked"] == s["answered"]:
        async with _lease(user, s) as held:
            if held:
                await _ask(user, s)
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
    if not said:
        await _move(user, s, state="retelling")
        return
    if not ideas:
        await _move(user, s, state="sealing")
        return
    try:
        findings, local = await asyncio.gather(
            examiner.examine(_caller(user, sid), book_title=s["book_title"], lens=s["lens"], retelling=said[0]["text"], ideas=ideas),
            _in_readers_language(user, sid, ideas))
    except AppError as e:
        log.warning("judging failed: %s", e.code)
        if e.status == 402 or s["judge_attempts"] + 1 >= MAX_JUDGE_ATTEMPTS:
            await _move(user, s, state="sealing", retell_note="ai_paused" if e.status == 402 else "not_judged")
        else:
            await _move(user, s, judge_attempts=s["judge_attempts"] + 1)
        return
    importance = {i["id"]: i["importance"] for i in ideas}
    probes = evidence.choose_probes((f.idea_id, importance[f.idea_id], f.judgement.label) for f in findings)
    async with transaction() as conn:
        if not await sessions.update_session(conn, uid, sid, s["version"], state="probing" if probes else "sealing", probe_ideas=probes):
            return
        await retell.set_local_texts(conn, uid, local)
        for f in findings:
            label = f.judgement.label
            await retell.set_verdict(conn, uid, sid, f.idea_id, label, "initial", probabilities=f.probabilities, threshold=f.judgement.threshold,
                                     excerpt=f.excerpt, note=f.note)
            await memory.add_event(conn, f.idea_id, label, evidence.rating(label), f"judge:{sid}:{f.idea_id}:{s['version']}", at=now, session_id=sid,
                                   previous=await memory.last_event(conn, f.idea_id, sid), probabilities=f.probabilities, threshold=f.judgement.threshold,
                                   model=prism.MODEL)
        await retell.set_queue(conn, uid, [f.idea_id for f in findings if evidence.should_queue(importance[f.idea_id], f.judgement.label)], True)
        await memory.rebuild(conn, uid, user["scheduler"], [f.idea_id for f in findings])
        counts = {label: n for label in evidence.TAU | {"unsure": 0} if (n := sum(f.judgement.label == label for f in findings))}
        await sessions.add_traces(conn, sid, [("examiner", 1, "judge", f"{len(findings)} ideas: " + ", ".join(f"{n} {label}" for label, n in counts.items())), ("examiner", 2, "choose", f"chose {len(probes)} for the student to ask about")])


async def _in_readers_language(user: dict[str, Any], session_id: str, ideas: Sequence[dict[str, Any]]) -> dict[str, str]:
    """A missing translation is not worth stopping for: the English is still there."""
    if user["speak_lang"] == "en-IN":
        return {}
    todo = [i for i in ideas if not i["text_local"]]
    done = await asyncio.gather(*(translate.from_english(_caller(user, session_id), i["text"], user["speak_lang"]) for i in todo), return_exceptions=True)
    return {i["id"]: t for i, t in zip(todo, done, strict=True) if isinstance(t, str) and t}


# The student

async def _leaks(caller: Caller, text: str, idea: dict[str, Any], own_words: Sequence[str]) -> bool:
    """A term the reader has already said gives nothing away."""
    unsaid = [t for t in idea["answer_terms"] if not names_an_answer(" ".join(own_words), [t])]
    return names_an_answer(text, unsaid) or await prism.leak_noul(caller, text, idea["text"]) >= SEMANTIC_LEAK


async def _ask(user: dict[str, Any], s: dict[str, Any]) -> None:
    uid, sid, turn = user["id"], s["id"], s["asked"]
    caller = _caller(user, sid)
    async with transaction() as conn:
        ideas = {i["id"]: i for i in await retell.page_ideas(conn, uid, sid)}
        said = await retell.utterances(conn, uid, sid)
        excerpts = {v["idea_id"]: v["excerpt"] for v in await retell.verdicts(conn, uid, sid)}
    idea = ideas.get(s["probe_ideas"][turn]) if turn < len(s["probe_ideas"]) else None
    if idea is None:  # every question asked, or the idea was deleted
        await _move(user, s, state="sealing")
        return
    own_words = tuple(u["text"] for u in said if u["role"] == "reader")
    cue, question, understanding, context, how = idea["cue"], GENERIC_QUESTION, None, None, "asked a fixed question"
    try:
        if (excerpt := excerpts.get(idea["id"])) and cue == GENERIC_CUE:
            cue = f'What did you mean by "{excerpt}"?'  # the reader's own words, so there is nothing to leak
        elif await _leaks(caller, cue, idea, own_words):
            cue = GENERIC_CUE
        question = cue
        ctx = student.StudentContext(s["book_title"], own_words, cue)
        reply = await student.ask(caller, ctx, user["speak_lang"])
        context, how = ctx.as_json(), "asked"
        leaked, understanding_leaked = await asyncio.gather(_leaks(caller, reply.question, idea, own_words), _leaks(caller, reply.understanding, idea, own_words))
        question = GENERIC_QUESTION if leaked else reply.question
        how = "question replaced: it gave the answer away" if leaked else how
        parroted = fuzz.partial_ratio(normalise(reply.understanding), normalise(" ".join(own_words))) >= 85
        understanding = None if understanding_leaked or parroted else reply.understanding
    except AppError as e:  # if the check itself failed, `question` is still one that code already trusts
        log.warning("student failed: %s", e.code)
    async with transaction() as conn:
        if await sessions.update_session(conn, uid, sid, s["version"]):
            await retell.add_utterance(conn, uid, sid, 2 * turn + 1, "student", question, "generated", lang=user["speak_lang"], idea_id=idea["id"],
                                       understanding=understanding, context=context)
            await sessions.add_traces(conn, sid, [("student", turn + 1, "ask", how)])


async def answer(user: dict[str, Any], session_id: str, turn: int, text: str, source: str) -> dict[str, Any]:
    uid, s = user["id"], await _load(user, session_id)
    if turn < s["answered"]:
        return await capture.view(user, session_id)  # the same answer sent twice
    if s["state"] != "probing" or turn != s["answered"] or s["asked"] != turn + 1:
        raise AppError(409, "session_wrong_state", "There is no question to answer right now.")
    async with _lease(user, s) as held:
        if not held:
            raise AppError(409, "session_busy", "Still working on your last answer.", True)
        async with transaction() as conn:
            said = {u["seq"]: u for u in await retell.utterances(conn, uid, session_id)}
            ideas = {i["id"]: i for i in await retell.page_ideas(conn, uid, session_id)}
        asked = said[2 * turn + 1]
        idea = ideas.get(asked["idea_id"])
        found = None
        if idea:
            try:
                probabilities = await prism.judge_probe(_caller(user, session_id), question=asked["text"], answer=text, idea=idea)
                found = evidence.judge(probabilities)
            except AppError as e:
                log.warning("probe grading failed: %s", e.code)  # keep the answer, leave the verdict alone
        async with transaction() as conn:
            last = turn + 1 >= len(s["probe_ideas"])
            if not await sessions.update_session(conn, uid, session_id, s["version"], state="sealing" if last else "probing"):
                raise AppError(409, "session_busy", "This session changed. Try again.", True)
            await retell.add_utterance(conn, uid, session_id, 2 * turn + 2, "reader", text, source, idea_id=idea["id"] if idea else None)
            if idea and found and found.label != "unsure":  # doubt must not erase the evidence we have
                before = next((v for v in await retell.verdicts(conn, uid, session_id) if v["idea_id"] == idea["id"]), None)
                fixed = found.label in KEPT
                await retell.set_verdict(conn, uid, session_id, idea["id"], found.label, "probe", probabilities=probabilities, threshold=found.threshold,
                                         excerpt=text if found.label != "could_not_answer" else None, note=before["note"] if before and not fixed else None)
                await memory.add_event(conn, idea["id"], found.label, evidence.rating(found.label), f"probe:{session_id}:{idea['id']}:{s['version']}", at=utcnow(),
                                       session_id=session_id, probabilities=probabilities, threshold=found.threshold, cued=True, model=prism.MODEL)
                if evidence.should_queue(idea["importance"], found.label):
                    await retell.set_queue(conn, uid, [idea["id"]], True)
                await memory.rebuild(conn, uid, user["scheduler"], [idea["id"]])
            await sessions.add_traces(conn, session_id, [("examiner", turn + 3, "judge_answer", found.label.replace("_", " ") if found else "not judged")])
    return await capture.view(user, session_id)


async def stop_student(user: dict[str, Any], session_id: str) -> dict[str, Any]:
    async with _locked(user, session_id) as (conn, s):
        if s["state"] == "probing":
            await sessions.update_session(conn, user["id"], session_id, s["version"], state="sealing")
        elif s["state"] not in ("sealing", "sealed"):
            raise AppError(409, "session_wrong_state", "Axo isn't here yet.")
    return await capture.view(user, session_id)


async def question_audio(user: dict[str, Any], session_id: str, turn: int) -> bytes:
    async with transaction() as conn:
        said = {u["seq"]: u for u in await retell.utterances(conn, user["id"], session_id)}
    asked = said.get(2 * turn + 1)
    if asked is None:
        raise not_found("question")
    return await tts.speak(_caller(user, session_id), asked["text"], spoken_language(asked["text"], user["speak_lang"]))


async def recap_audio(user: dict[str, Any], session_id: str) -> bytes:
    async with transaction() as conn:
        s = await sessions.session(conn, user["id"], session_id)
        before = await retell.previously(conn, user["id"], s["book_id"]) if s else None
    if before is None or before["session_id"] != session_id:
        raise not_found("recap")
    text = " ".join(filter(None, (before["text"], before["open_question"])))
    return await tts.speak(_caller(user, session_id), text, spoken_language(text, user["speak_lang"]))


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
    # Showing an idea before the reader answers about it would hand them the answer.
    waiting = set(s["probe_ideas"][s["answered"]:]) if s["state"] == "probing" else set()
    answers = {u["seq"]: u["text"] for u in said if u["role"] == "reader"}
    return {
        **{k: s[k] for k in ("id", "state", "book_title", "page_from", "page_to", "verified_pages", "takeaway", "action_line", "open_question", "hunt_question")},
        "logged_pages": s["page_to"] - s["page_from"] + 1,
        "transcript": answers.get(0),
        "items": [{**{k: i[k] for k in ("verdict_id", "idea_id", "label", "source", "excerpt", "note", "text", "text_local", "quote", "page_no")},
                   "core": i["importance"] == 3, "hidden": False} for i in items if i["idea_id"] not in waiting],
        "hidden_count": sum(i["idea_id"] in waiting for i in items),
        "questions": [{"turn": u["seq"] // 2, "question": u["text"], "understanding": u["understanding"], "answer": answers.get(u["seq"] + 1)}
                      for u in said if u["role"] == "student"],
        "questions_planned": len(s["probe_ideas"]),
        "suggested_question": _still_open(said, items),
        "spark": link,
        "library": {"slug": s["library_slug"], "sitting": sitting_at(s["page_to"]), "sittings": sitting_at(s["total_pages"])} if s["library_slug"] else None,
    }


def _still_open(said: Sequence[dict[str, Any]], items: Sequence[dict[str, Any]]) -> str | None:
    """The student's last question that the reader hasn't settled. It becomes tomorrow's cliffhanger."""
    settled = {i["idea_id"] for i in items if i["label"] in KEPT}
    return next((u["text"] for u in reversed(said) if u["role"] == "student" and u["idea_id"] not in settled and u["text"] != GENERIC_QUESTION), None)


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
        said = await retell.utterances(conn, user["id"], session_id)
        items = await retell.verdicts(conn, user["id"], session_id)
    waiting = set(s["probe_ideas"][s["answered"]:]) if s["state"] == "probing" else set()
    return {"steps": steps, "calls": calls, "total_inr": sum(c["est_inr"] for c in calls), "rejected_count": s["rejected_count"], "keyterms": s["keyterms"],
            "student_contexts": [{"turn": u["seq"] // 2, "sent": u["context"]} for u in said if u["role"] == "student"],
            "verdicts": [{k: i[k] for k in ("text", "label", "source", "probabilities", "threshold")} for i in items if i["idea_id"] not in waiting]}


# Seal

async def close(user: dict[str, Any], session_id: str, takeaway: str, action_line: str | None, open_question: str | None) -> dict[str, Any]:
    """Finish the session. Works at any point and with Sarvam down: a takeaway is never blocked by a check that can't run."""
    uid, s = user["id"], await _load(user, session_id)
    if s["state"] == "sealed":
        if s["takeaway"] == takeaway:
            return await report(user, session_id)
        raise AppError(409, "session_wrong_state", "This session is already sealed.")
    async with transaction() as conn:
        ideas = await retell.page_ideas(conn, uid, session_id)
        pages = await sessions.pages(conn, uid, session_id)
        if open_question is None:
            open_question = _still_open(await retell.utterances(conn, uid, session_id), await retell.verdicts(conn, uid, session_id))
    check = seal.check_takeaway(takeaway, [i["quote"] for i in ideas])
    if not check.ok:
        raise AppError(422, check.code or "takeaway_refused", check.message or "")
    if check.cross_script_quotes:
        try:
            if await prism.translated_quote_noul(_caller(user, session_id), takeaway, check.cross_script_quotes) > seal.TRANSLATION_COPY:
                raise AppError(422, "takeaway_copied", seal.COPIED)
        except AppError as e:
            if e.code == "takeaway_copied":
                raise
            log.warning("translation check skipped: %s", e.code)
    now = utcnow()
    async with _locked(user, session_id) as (conn, current):
        if current["state"] == "sealed":
            raise AppError(409, "session_wrong_state", "This session is already sealed.")
        await sessions.update_session(conn, uid, session_id, current["version"], state="sealed", takeaway=takeaway, action_line=action_line,
                                      open_question=open_question, sealed_at=now)
        await retell.delete_audio(conn, uid, session_id)
        await sessions.purge_session_text(conn, uid, session_id)
        if not ideas:
            await sessions.add_own_words(conn, uid, s["book_id"], session_id, new_id(), takeaway,
                                         f"What did you take away from pages {s['page_from']} to {s['page_to']} of {s['book_title']}?")
        await memory.rebuild(conn, uid, user["scheduler"])
        notes = await retell.takeaways(conn, uid, s["book_id"])
        elsewhere = await retell.kept_elsewhere(conn, uid, s["book_id"], spark.MAX_IDEAS)
    await capture.drop_copies(uid, pages)
    text, link = await asyncio.gather(recap.compose(_caller(user, session_id), notes), spark.find(_caller(user, session_id), ideas, elsewhere))
    async with transaction() as conn:
        await retell.set_recap(conn, uid, session_id, text)
        if link:
            await retell.set_spark(conn, uid, session_id, link)
    return await report(user, session_id)
