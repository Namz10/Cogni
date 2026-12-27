"""Check my memory: retell, judge, show, seal. Real routes, SDK and database; only Sarvam's servers are fake."""

import json
import secrets

import pytest
from fake_sarvam import FakeSarvam

from app.db.repos import capture as sessions
from app.db.repos import memory
from app.services import loop

CANARY = "zorblax"
RETELLING = "Marcus expects rude people. वो अच्छे और बुरे का फर्क नहीं जानते। We are made to work together."
WAV = b"RIFF\x00\x00\x00\x00WAVE"


@pytest.fixture
def sarvam(monkeypatch, database):
    fake = FakeSarvam({})
    fake.patch(monkeypatch)
    return fake


@pytest.fixture
def start(new_client, query):
    """A session with ideas already proved from its pages. `ideas` is a list of (text, importance)."""
    async def run(ideas=(("Idea one", 3),), state="retelling", keyterms=(), **user):
        c = await new_client(**user)
        c.book = (await c.post("/books", json={"title": "Meditations"})).json()
        c.session = (await c.post("/sessions", json={"book_id": c.book["id"], "page_from": 41, "page_to": 52})).json()
        c.at, c.ideas = f"/sessions/{c.session['id']}", []
        for n, (text, importance) in enumerate(ideas):
            c.ideas.append(secrets.token_hex(8))
            await query("""INSERT INTO ideas (id, user_id, book_id, session_id, text, quote, page_no, origin, kind, importance, in_queue, cue, answer_terms)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, 'page', 'claim', %s, %s, %s, %s)""",
                        (c.ideas[-1], c.user["id"], c.book["id"], c.session["id"], text, f"the {CANARY} quote about {text} on the page", 43 + n, importance, importance == 3,
                         f"What about part {n}?", json.dumps([CANARY])))
        if ideas:
            await query("UPDATE reading_sessions SET state = %s, verified_pages = 2, keyterms = %s WHERE id = %s", (state, json.dumps(list(keyterms)), c.session["id"]))
        return c
    return run


async def settle(c, polls=8):
    for _ in range(polls):
        s = (await c.get(f"{c.at}/status")).json()
        if s["step"] not in ("transcribing", "judging", "reading_pages", "finding_ideas"):
            return s
    raise AssertionError(f"still working: {s}")


async def tell(c, text=RETELLING):
    assert (await c.post(f"{c.at}/retell", json={"text": text})).status_code == 200
    return await settle(c)


async def speak(c, *clips):
    for n, clip in enumerate(clips):
        r = await c.post(f"{c.at}/audio?seq={n}", files={"file": ("a.wav", clip, "audio/wav")})
        assert r.status_code == 204, r.text
    return await c.post(f"{c.at}/retell", json={"chunks": len(clips)})


async def report(c):
    return (await c.get(f"{c.at}/report")).json()


# Speech

async def test_deferred_stt_waits_for_keyterms(start, sarvam, query):
    c = await start(state="capturing")
    sarvam.heard = {b"clip-one": "Marcus says hello.", b"clip-two": "फिर वो चला गया।"}
    await query("INSERT INTO page_assets (id, user_id, session_id, page_no, sha256, status, purge_after, position, attempts) VALUES (%s, %s, %s, 43, 'x', 'uploaded', now() + INTERVAL '1 day', 1, 1)",
                (secrets.token_hex(8), c.user["id"], c.session["id"]))
    r = await speak(c, WAV + b"clip-one", WAV + b"clip-two")
    assert r.json()["state"] == "capturing"
    await c.get(f"{c.at}/status")
    assert sarvam.transcribed == []  # the pages are still being read, so the book's terms aren't known yet
    await query("DELETE FROM page_assets WHERE session_id = %s", (c.session["id"],))
    await query("UPDATE reading_sessions SET state = 'judging', keyterms = '[\"Marcus Aurelius\"]' WHERE id = %s", (c.session["id"],))
    await settle(c)
    assert len(sarvam.transcribed) == 2 and all(b"Marcus Aurelius" in t and b"codemix" in t for t in sarvam.transcribed)
    assert (await report(c))["transcript"] == "Marcus says hello. फिर वो चला गया।"  # in order


async def test_slow_pages_never_hold_the_words_hostage(start, sarvam, query):
    c = await start(state="capturing")
    sarvam.heard = {b"clip": "Hello there."}
    await speak(c, WAV + b"clip")
    await query("UPDATE reading_sessions SET retold_at = now() - INTERVAL '46 seconds', lease_until = now() + INTERVAL '1 minute' WHERE id = %s", (c.session["id"],))
    await c.get(f"{c.at}/status")
    assert len(sarvam.transcribed) == 1 and b"\r\nnull\r\n" in sarvam.transcribed[0]  # the SDK's way of sending no keyterms
    row = (await query("SELECT state, lease_until IS NOT NULL AS leased FROM reading_sessions WHERE id = %s", (c.session["id"],)))[0]
    assert row == {"state": "capturing", "leased": True}  # the page reading that is under way was left alone


async def test_audio_purged_after_stt(start, sarvam, query):
    c = await start()
    sarvam.heard = {b"clip": RETELLING}
    await speak(c, WAV + b"clip")
    assert len(await query("SELECT 1 FROM audio_chunks WHERE session_id = %s", (c.session["id"],))) == 1
    await settle(c)
    assert await query("SELECT 1 FROM audio_chunks WHERE session_id = %s", (c.session["id"],)) == []


async def test_failed_speech_keeps_the_recording_and_silence_asks_again(start, sarvam, query):
    c = await start()
    sarvam.speech_status = 500
    await speak(c, WAV + b"clip")
    s = await settle(c)
    assert (s["state"], s["step"]) == ("retelling", "say_again") and "It's saved" in s["progress_msg"]
    sarvam.speech_status, sarvam.heard = 200, {b"clip": RETELLING}
    assert (await c.post(f"{c.at}/retell", json={"chunks": 1})).status_code == 200  # no need to speak again
    assert (await settle(c))["state"] == "sealing"
    d = await start()
    await speak(d, WAV + b"silence")
    assert "didn't hear any words" in (await settle(d))["progress_msg"]
    assert (await d.post(f"{d.at}/retell", json={"chunks": 1})).json()["error"]["code"] == "audio_missing"


async def test_a_short_clip_becomes_text_and_is_not_stored(start, sarvam, query):
    c = await start(keyterms=["Epictetus"])
    sarvam.heard = {b"clip": "मुझे याद नहीं"}
    r = await c.post("/speech", files={"file": ("a.webm", b"\x1aE\xdf\xa3clip", "audio/webm")}, data={"session_id": c.session["id"]})
    assert r.json() == {"text": "मुझे याद नहीं", "lang": "hi-IN"} and b"Epictetus" in sarvam.transcribed[0]
    assert (await c.post("/speech", files={"file": ("a.wav", b"<html>", "audio/wav")})).status_code == 415
    other = await start()
    assert (await other.post("/speech", files={"file": ("a.wav", WAV, "audio/wav")}, data={"session_id": c.session["id"]})).status_code == 404


# Judging

async def test_no_source_never_grades(start, sarvam, query):
    c = await start(ideas=())
    s = await tell(c)
    assert s["state"] == "sealing" and sarvam.decisions == [] and sarvam.chats == []
    r = await c.post(f"{c.at}/seal", json={"takeaway": "Difficult people can't really harm me at all"})
    assert r.json()["items"] == []
    row = (await query("SELECT origin, quote, in_queue, cue FROM ideas WHERE session_id = %s", (c.session["id"],)))[0]
    assert row == {"origin": "own_words", "quote": None, "in_queue": True, "cue": "What did you take away from pages 41 to 52 of Meditations?"}


async def test_prism_receives_quote_and_lens(start, sarvam):
    c = await start()
    await tell(c)
    judged = next(d for d in sarvam.decisions if "retelling" in d["state"])
    assert judged["state"] == {"book_title": "Meditations", "lens": "absorb", "retelling": RETELLING}
    assert f"the {CANARY} quote about Idea one" in judged["questions"]["idea_0"]["instructions"]


async def test_silence_gets_no_rating_and_minor_ideas_stay_out_of_the_queue(start, sarvam, query):
    c = await start([("Core kept", 3), ("Minor missing", 1), ("Minor shaky", 2)])
    sarvam.labels = {"Minor missing": "absent", "Minor shaky": "partial"}
    await tell(c)
    rows = {r["text"]: r for r in await query(
        "SELECT i.text, i.in_queue, e.verdict, e.rating, m.due_at IS NOT NULL AS scheduled FROM ideas i JOIN review_events e ON e.idea_id = i.id LEFT JOIN idea_memory m ON m.idea_id = i.id WHERE i.session_id = %s",
        (c.session["id"],))}
    assert (rows["Minor missing"]["verdict"], rows["Minor missing"]["rating"], rows["Minor missing"]["in_queue"]) == ("absent", None, False)
    assert (rows["Core kept"]["rating"], rows["Core kept"]["scheduled"]) == (3, True)
    assert (rows["Minor shaky"]["rating"], rows["Minor shaky"]["in_queue"]) == (2, True)


@pytest.mark.parametrize(("copied", "shown"), [("marcus expects  rude people", "Marcus expects rude people"), ("the book says be kind", None)])
async def test_excerpts_are_the_readers_own_words(start, sarvam, copied, shown):
    sarvam.pointed_words = copied
    c = await start([("Idea one", 3)])
    sarvam.labels = {"Idea one": "contradicted"}
    await tell(c)
    item = (await report(c))["items"][0]
    assert (item["excerpt"], item["note"]) == (shown, "You said X; the page says Y.")


async def test_grading_failure_keeps_the_words_and_invents_nothing(start, sarvam, env):
    c = await start()
    env(DAILY_USER_CAP_INR=0)
    s = await tell(c)
    assert (s["state"], s["step"]) == ("sealing", "no_verdicts") and "paused" in s["progress_msg"]
    r = await report(c)
    assert (r["items"], r["transcript"]) == ([], RETELLING)
    assert (await c.post(f"{c.at}/seal", json={"takeaway": "Other people cannot really harm who I am"})).status_code == 200


async def test_fixing_the_transcript_judges_again(start, sarvam, query):
    c = await start([("Idea one", 1)])
    sarvam.labels = {"Idea one": "absent"}
    await tell(c)
    sarvam.labels = {}
    assert (await c.patch(f"{c.at}/transcript", json={"text": "What I really said"})).json()["state"] == "judging"
    await settle(c)
    r = await report(c)
    assert (r["transcript"], [i["label"] for i in r["items"]]) == ("What I really said", ["recalled"])
    events = await query("SELECT id, verdict, previous_event_id FROM review_events WHERE idea_id = %s ORDER BY created_at", (c.ideas[0],))
    assert [e["verdict"] for e in events] == ["absent", "recalled"] and events[1]["previous_event_id"] == events[0]["id"]


async def test_override_chains_previous_event(start, sarvam, query):
    c = await start()
    sarvam.labels = {"Idea one": "contradicted"}
    await tell(c)
    verdict = (await report(c))["items"][0]["verdict_id"]
    for _ in range(2):  # a double tap counts once
        r = await c.post(f"/verdicts/{verdict}/override", json={"label": "recalled", "note": "I said that"})
        assert [(i["label"], i["source"]) for i in r.json()["items"]] == [("recalled", "override")]
    events = await query("SELECT id, verdict, rating, previous_event_id, override_note FROM review_events WHERE idea_id = %s ORDER BY created_at", (c.ideas[0],))
    assert [(e["verdict"], e["rating"]) for e in events] == [("contradicted", 1), ("recalled", 3)]
    assert events[1]["previous_event_id"] == events[0]["id"] and events[1]["override_note"] == "I said that"
    assert [v["is_current"] for v in await query("SELECT is_current FROM verdicts WHERE idea_id = %s ORDER BY created_at", (c.ideas[0],))] == [False, True]
    other = await start()
    assert (await other.post(f"/verdicts/{verdict}/override", json={"label": "absent"})).status_code == 404


async def test_ideas_are_shown_in_the_readers_language(start, sarvam):
    c = await start([("Idea one", 1)], speak_lang="ta-IN")
    await tell(c)
    assert (await report(c))["items"][0]["text_local"] == "अनुवाद: Idea one"
    assert sarvam.translated[0]["target_language_code"] == "ta-IN"


# The results

async def test_a_check_shows_everything_at_once_and_asks_nothing(start, sarvam):
    c = await start([("Kept idea", 3), ("Missed idea", 3), ("Wrong idea", 2), ("Doubtful idea", 1)])
    sarvam.labels = {"Missed idea": "absent", "Wrong idea": "contradicted", "Doubtful idea": "partial"}
    s = await tell(c)
    assert (s["state"], s["step"]) == ("sealing", "done")
    r = await report(c)
    assert {i["text"]: i["label"] for i in r["items"]} == {"Kept idea": "recalled", "Missed idea": "absent", "Wrong idea": "contradicted", "Doubtful idea": "partial"}
    assert all(CANARY in i["quote"] and i["page_no"] for i in r["items"])  # a pointer to the page for every one, missed ones above all
    assert r["questions"] == [] and not any("ask" in json.dumps(b.get("tools") or []) for b in sarvam.chats)
    for path in ("answers", "student/stop"):
        assert (await c.post(f"{c.at}/{path}", json={})).status_code in (404, 405)


async def test_the_open_question_comes_from_the_most_important_thing_left_out(start, sarvam, query):
    c = await start([("Core kept", 3), ("Core wrong", 3), ("Minor missed", 1)])
    sarvam.labels = {"Core wrong": "contradicted", "Minor missed": "absent"}
    await tell(c)
    assert (await report(c))["suggested_question"] == "What about part 2?"  # left out comes before got differently
    await query("UPDATE ideas SET cue = 'What else mattered in that part?' WHERE id = %s", (c.ideas[2],))
    assert (await report(c))["suggested_question"] == "What about part 1?"  # a vague question is no reason to come back
    d = await start()
    await tell(d)
    assert (await report(d))["suggested_question"] is None


async def test_a_session_left_in_the_old_question_step_goes_on_to_its_results(start, sarvam, query):
    c = await start()
    await tell(c)
    await query("UPDATE reading_sessions SET state = 'probing' WHERE id = %s", (c.session["id"],))
    await query("INSERT INTO utterances (id, session_id, role, seq, text, input) VALUES (%s, %s, 'student', 1, 'Why is that?', 'generated')", (secrets.token_hex(8), c.session["id"]))
    assert (await c.get(f"{c.at}/status")).json()["state"] == "sealing"
    r = await report(c)
    assert r["items"] and r["questions"] == [{"question": "Why is that?", "answer": None}]
    assert (await c.get("/today")).json()["open_session"]["state"] == "sealing"
    assert (await c.post(f"{c.at}/seal", json={"takeaway": "Other people cannot really harm who I am"})).json()["state"] == "sealed"


async def test_tts_routing(start, sarvam):
    for lang, model, kept in (("hi-IN", "bulbul:v4-flash", "गुस्से में दूसरों को नहीं खुद को देखना है"), ("ml-IN", "bulbul:v3", "മറ്റുള്ളവർ എന്നെ ശരിക്കും വേദനിപ്പിക്കില്ല എന്ന് ഞാൻ ഓർക്കും"),
                              ("od-IN", "bulbul:v3", "ଅନ୍ୟମାନେ ମୋତେ ପ୍ରକୃତରେ କ୍ଷତି କରିପାରିବେ ନାହିଁ ବୋଲି ମନେ ରଖିବି")):
        c = await start(ideas=(), speak_lang=lang)
        assert (await c.post(f"{c.at}/seal", json={"takeaway": kept})).status_code == 200
        r = await c.get(f"{c.at}/recap/audio")
        assert (r.content, r.headers["content-type"], r.headers["cache-control"]) == (b"ID3sound", "audio/mpeg", "private, max-age=86400")
        assert (sarvam.spoken[-1]["model"], sarvam.spoken[-1]["language_code"]) == (model, lang)


# Seal

async def test_seal_is_atomic(start, sarvam, query, monkeypatch):
    c = await start()
    await tell(c)
    await query("INSERT INTO page_assets (id, user_id, session_id, page_no, sha256, status, ocr_text, purge_after) VALUES (%s, %s, %s, 43, 'x', 'parsed', 'page text', now() + INTERVAL '1 day')",
                (secrets.token_hex(8), c.user["id"], c.session["id"]))
    real = memory.rebuild

    async def crash(*_):
        raise RuntimeError("power cut")
    monkeypatch.setattr(loop.memory, "rebuild", crash)
    body = {"takeaway": "People act badly when they cannot tell good from evil"}
    with pytest.raises(RuntimeError):
        await c.post(f"{c.at}/seal", json=body)
    row = (await query("SELECT s.state, s.takeaway, p.ocr_text FROM reading_sessions s JOIN page_assets p ON p.session_id = s.id WHERE s.id = %s", (c.session["id"],)))[0]
    assert row == {"state": "sealing", "takeaway": None, "ocr_text": "page text"}
    monkeypatch.setattr(loop.memory, "rebuild", real)
    assert (await c.post(f"{c.at}/seal", json=body)).json()["state"] == "sealed"
    assert (await c.post(f"{c.at}/seal", json=body)).status_code == 200  # a retry after a lost reply
    assert (await query("SELECT ocr_text FROM page_assets WHERE session_id = %s", (c.session["id"],)))[0]["ocr_text"] is None


async def test_cross_script_seal_check(start, sarvam):
    c = await start()
    await tell(c)
    sarvam.nouls["takeaway"] = 0.95
    copied = await c.post(f"{c.at}/seal", json={"takeaway": "एक दूसरे के ख़िलाफ़ काम करना प्रकृति के विरुद्ध है"})
    assert (copied.status_code, copied.json()["error"]["code"]) == (422, "takeaway_copied")
    sarvam.nouls["takeaway"] = 0.1
    assert (await c.post(f"{c.at}/seal", json={"takeaway": "कल सुबह मैं गुस्सा करने से पहले यह याद करूँगी"})).status_code == 200


async def test_seal_works_with_everything_down(start, sarvam, env):
    c = await start()
    env(SARVAM_API_KEY="", GLOBAL_DAILY_CAP_INR=0)
    r = await c.post(f"{c.at}/seal", json={"takeaway": "गुस्से में दूसरों को नहीं खुद को देखना है"})
    assert (r.status_code, r.json()["state"]) == (200, "sealed")


async def test_previously_and_the_cliffhanger(start, sarvam, query):
    c = await start()
    sarvam.labels = {"Idea one": "partial"}
    await tell(c)
    sarvam.chats.clear()
    first = "People act badly when they cannot tell good from evil"
    assert (await c.post(f"{c.at}/seal", json={"takeaway": first, "open_question": "Why can't they?"})).json()["open_question"] == "Why can't they?"
    p = (await c.get("/today")).json()["previously"]
    assert (p["text"], p["open_question"]) == (first, "Why can't they?") and sarvam.chats == []  # one note needs no model
    assert (await c.get(f"{c.at}/recap/audio")).content == b"ID3sound"

    async def another(takeaway):
        s = (await c.post("/sessions", json={"book_id": c.book["id"], "page_from": 60, "page_to": 61})).json()
        await c.post(f"/sessions/{s['id']}/seal", json={"takeaway": takeaway})
        return (await c.get("/today")).json()["previously"]["text"]
    sarvam.recap = "People act badly when they cannot tell good from evil, and I am part of the whole universe."
    assert await another("I am a small part of the whole universe") == sarvam.recap
    sarvam.recap = "Marcus Aurelius was a Roman emperor who later died near the Danube frontier."
    assert await another("The ruling part of me should stay in charge") == "The ruling part of me should stay in charge"  # not the reader's words


async def test_late_page_reading_cannot_reopen_a_sealed_session(start, sarvam, query):
    c = await start(state="capturing")
    version = (await query("SELECT version FROM reading_sessions WHERE id = %s", (c.session["id"],)))[0]["version"]
    await c.post(f"{c.at}/seal", json={"takeaway": "Other people cannot really harm who I am"})
    from app.db.pool import transaction
    async with transaction() as conn:
        assert not await sessions.update_session(conn, c.user["id"], c.session["id"], version, state="judging")
    assert (await report(c))["state"] == "sealed"


async def test_two_tabs_polling_judge_once(start, sarvam):
    import asyncio
    c = await start()
    await c.post(f"{c.at}/retell", json={"text": RETELLING})
    await asyncio.gather(*(c.get(f"{c.at}/status") for _ in range(4)))
    await settle(c)
    assert sum("retelling" in d["state"] for d in sarvam.decisions) == 1


async def test_nobody_else_can_touch_a_session(start, sarvam):
    c, other = await start(), await start()
    await tell(c)
    for method, path, body in (("get", "status", None), ("get", "report", None), ("get", "trace", None), ("post", "retell", {"text": "x"}), ("patch", "transcript", {"text": "x"}),
                               ("post", "seal", {"takeaway": "six words are needed to seal"}),
                               ("get", "recap/audio", None)):
        r = await other.request(method, f"{c.at}/{path}", json=body)
        assert r.status_code == 404, path
    assert (await other.post(f"{c.at}/audio?seq=0", files={"file": ("a.wav", WAV, "audio/wav")})).status_code == 404
