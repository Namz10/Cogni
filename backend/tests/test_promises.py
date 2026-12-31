"""What Cogni promises across screens: numbers that agree, words that stay the reader's, data that goes when we said it would."""

import asyncio
import json
from datetime import UTC, date, datetime, timedelta

import pytest
from test_hooks import IST, STORY, WHISTLE, clock, device, home, leave, phones, read, says  # noqa: F401
from test_loop import WAV, report, settle, speak, start, tell  # noqa: F401
from test_vault import later, sarvam  # noqa: F401

from app.api import hooks as hooks_api
from app.db.pool import transaction
from app.domain import streak
from app.domain.nudges import lifetime
from app.services import capture, doubts, library

SCHEDULE = {"headers": {"Authorization": "Bearer a-secret-for-this-test"}}


@pytest.fixture(autouse=True)
def only_written_questions(monkeypatch):
    """The story's own questions would answer for the writer, which these tests are about."""
    for part in library.parts_of(STORY):
        monkeypatch.delitem(part, "question", raising=False)


async def today(c):
    return (await c.get("/today")).json()


# Memory and Home say the same


async def test_home_never_announces_a_check_nobody_finished(start, sarvam, query):  # noqa: F811
    c = await start()
    await query("INSERT INTO idea_memory (idea_id, card_json, ladder_step, due_at) VALUES (%s, '{}', 0, now() - INTERVAL '1 hour')", (c.ideas[0],))
    assert (await today(c))["due_ideas"] == [] == (await c.get("/reviews/due")).json()  # its cue would give the check away
    await tell(c)
    await query("UPDATE idea_memory SET due_at = now() - INTERVAL '1 hour' WHERE idea_id = %s", (c.ideas[0],))
    assert [i["id"] for i in (await today(c))["due_ideas"]] == [i["idea_id"] for i in (await c.get("/reviews/due")).json()] == [c.ideas[0]]


async def test_questions_a_day_is_a_limit_for_the_day(start, sarvam, query):  # noqa: F811
    c = await start([(f"Idea {n}", 3) for n in range(7)])
    await c.patch("/me", json={"review_cap": 4})
    await tell(c)
    await query("UPDATE idea_memory SET due_at = now() - INTERVAL '1 hour' WHERE idea_id = ANY(%s)", (c.ideas,))
    asked = []
    while due := (await c.get("/reviews/due")).json():
        assert len(due) == len((await today(c))["due_ideas"])
        for d in due:
            assert (await c.post(f"/reviews/{d['idea_id']}", json={"self_rating": "forgot"})).status_code == 200
            asked.append(d["idea_id"])
    assert len(asked) == 4


def test_a_day_starts_where_the_last_one_ended():
    start = streak.day_start(date(2026, 12, 29), IST, 4)
    assert streak.local_day(start, IST, 4) == date(2026, 12, 29) and streak.local_day(start - timedelta(seconds=1), IST, 4) == date(2026, 12, 28)


async def test_two_answers_at_once_count_once(start, sarvam, query):  # noqa: F811
    c = await start()
    await tell(c)
    await query("UPDATE idea_memory SET due_at = now() - INTERVAL '1 hour' WHERE idea_id = %s", (c.ideas[0],))
    got = await asyncio.gather(*(c.post(f"/reviews/{c.ideas[0]}", json={"self_rating": "forgot"}, headers={"Idempotency-Key": k}) for k in ("one-answer", "another-one")))
    assert sorted(r.status_code for r in got) == [200, 409]
    assert len(await query("SELECT 1 FROM review_events WHERE idea_id = %s AND session_id IS NULL", (c.ideas[0],))) == 1


async def test_the_export_holds_everything_memory_shows(start, sarvam):  # noqa: F811
    c = await start()
    await tell(c)  # looked at, never finished
    d = (await c.get("/export.md")).text
    assert "ideas: 1" in d and "Idea one" in d and '["Meditations"]' in d
    e = await start(ideas=())
    await tell(e, "Difficult people cannot harm me")
    await e.post(f"{e.at}/seal", json={})
    said = (await e.get("/export.md")).text
    assert "Difficult people cannot harm me" in said and "in your own words" in said and "None" not in said


# The reader has the last word


async def test_a_correction_survives_judging_again(start, sarvam, query):  # noqa: F811
    c = await start([("Idea one", 3), ("Idea two", 1)])
    sarvam.labels = {"Idea one": "absent", "Idea two": "absent"}
    await tell(c)
    mine = next(i for i in (await report(c))["items"] if i["text"] == "Idea one")
    await c.post(f"/verdicts/{mine['verdict_id']}/override", json={"label": "recalled"})
    assert (await query("SELECT in_queue FROM ideas WHERE id = %s", (c.ideas[1],)))[0]["in_queue"]
    sarvam.labels = {"Idea one": "contradicted"}
    await c.patch(f"{c.at}/transcript", json={"text": "What I really said"})
    await settle(c)
    assert {i["text"]: (i["label"], i["source"]) for i in (await report(c))["items"]} == {"Idea one": ("recalled", "override"), "Idea two": ("recalled", "initial")}
    assert [e["verdict"] for e in await query("SELECT verdict FROM review_events WHERE idea_id = %s ORDER BY created_at", (c.ideas[0],))] == ["absent", "recalled"]
    assert not (await query("SELECT in_queue FROM ideas WHERE id = %s", (c.ideas[1],)))[0]["in_queue"]  # a small idea they had after all


async def test_new_words_can_undo_a_correction_that_went_against_the_reader(start, sarvam):  # noqa: F811
    c = await start([("Idea one", 3)])
    sarvam.labels = {"Idea one": "absent"}
    await tell(c)
    mine = (await report(c))["items"][0]
    await c.post(f"/verdicts/{mine['verdict_id']}/override", json={"label": "contradicted"})  # "I had that wrong"
    sarvam.labels = {"Idea one": "recalled"}
    await c.patch(f"{c.at}/transcript", json={"text": "Now I have it right"})
    await settle(c)
    assert [(i["label"], i["source"]) for i in (await report(c))["items"]] == [("recalled", "initial")]


async def test_a_guess_belongs_to_its_question(sarvam, new_client, query):  # noqa: F811
    c = await new_client()
    book = (await read(c, 1))["book_id"]
    second = "Who would lock their door against their own family?"
    sarvam.recap = says(WHISTLE, second)
    await leave(c)
    await c.post(f"/books/{book}/hook/seen", json={"after_page": 2, "n": 0})
    await c.post(f"/books/{book}/hook/seen", json={"after_page": 2, "n": 0, "guess": "To call a dog"})
    assert (await home(c))["guess"] == "To call a dog"
    await c.post(f"/books/{book}/hook/seen", json={"after_page": 2, "n": 1})
    s = await read(c, 2)
    answered = (await c.get(f"/sessions/{s['id']}/after")).json()["answered"]
    assert (answered["question"], answered["guess"]) == (second, None)


# Nothing is left hanging


async def test_a_recording_deleted_before_it_was_written_down_asks_again(start, sarvam, query):  # noqa: F811
    c = await start()
    await speak(c, WAV + b"clip")
    await query("DELETE FROM audio_chunks WHERE session_id = %s", (c.session["id"],))
    for _ in range(3):
        s = (await c.get(f"{c.at}/status")).json()
    assert (s["state"], s["step"], s["retold"]) == ("retelling", "say_again", False)
    assert (await tell(c))["state"] == "sealing"


async def test_a_check_left_open_is_there_tomorrow_until_they_read_on(start, sarvam, query):  # noqa: F811
    c = await start()
    await c.post(f"{c.at}/check", json={"wanted": True})
    await query("UPDATE reading_sessions SET local_day = local_day - 1, created_at = created_at - INTERVAL '1 day' WHERE id = %s", (c.session["id"],))
    left = (await today(c))["open_session"]
    assert left["id"] == c.session["id"] and left["local_day"] != (await today(c))["local_day"]
    await c.post("/sessions", json={"book_id": c.book["id"], "page_from": 53, "page_to": 60})
    assert (await today(c))["open_session"] is None


# Which book, and where in it


async def test_a_book_added_only_to_ask_lumen_pushes_nothing_aside(sarvam, new_client):  # noqa: F811
    c = await new_client()
    story = (await read(c, 1))["book_id"]
    other = (await c.post("/books", json={"title": "A Textbook", "status": "paused"})).json()
    assert (await today(c))["active_book"]["id"] == story
    await c.post("/sessions", json={"book_id": other["id"], "page_from": 1, "page_to": 5})  # now they are reading it
    t = await today(c)
    assert (t["active_book"]["id"], t["active_book"]["status"], t["next_page"]) == (other["id"], "reading", 6)


async def test_the_last_part_finishes_the_book(sarvam, new_client):  # noqa: F811
    c = await new_client()
    slug = "kabuliwala"
    parts = len(library.parts_of(slug))
    await read(c, parts, slug)
    t = await today(c)
    assert (t["active_book"]["status"], t["next_page"]) == ("finished", None)  # something to celebrate, not an empty Home
    await read(c, 1, slug)
    assert ((t := await today(c))["active_book"]["status"], t["next_page"]) == ("reading", 3)
    await read(c, parts, slug)
    await read(c, 1, STORY)
    assert (await today(c))["active_book"]["library_slug"] == STORY


async def test_going_back_a_part_does_not_move_the_reader_back(sarvam, new_client):  # noqa: F811
    c = await new_client()
    for n in (1, 2, 1):
        s = await read(c, n)
    sarvam.recap = says(WHISTLE, n=3)
    await leave(c)
    t = await today(c)
    assert (t["next_page"], t["hook"]["after_page"], t["hook"]["question"]) == (5, 4, WHISTLE)
    assert (await c.post(f"/books/{s['book_id']}/hook")).json()["after_page"] == 4


# The habit


def test_aiming_higher_takes_nothing_away():
    day = date(2026, 12, 20)
    log = {day + timedelta(days=n): 3 for n in range(9)}
    under = dict.fromkeys(log, 2)
    assert streak.replay(log, 5, max(log), under).days == 8  # today follows the new minimum, the days before keep theirs
    assert streak.replay(log, 2, max(log), dict.fromkeys(log, 5)).days == 1  # and lowering it invents nothing


async def test_a_new_minimum_holds_from_today_on(new_client, query):
    c = await new_client()
    book = (await c.post("/books", json={"title": "Meditations"})).json()
    s = (await c.post("/sessions", json={"book_id": book["id"], "page_from": 1, "page_to": 3})).json()
    await query("UPDATE reading_sessions SET local_day = local_day - 1, created_at = created_at - INTERVAL '1 day' WHERE id = %s", (s["id"],))
    await c.patch("/me", json={"floor_pages": 5})
    assert (await today(c))["streak"]["days"] == 1
    await c.post("/sessions", json={"book_id": book["id"], "page_from": 4, "page_to": 6})
    assert not (await today(c))["streak"]["floor_met"]
    await c.patch("/me", json={"floor_pages": 2})
    assert (await today(c))["streak"]["days"] == 2
    assert [r["floor_pages"] for r in await query("SELECT floor_pages FROM reading_sessions WHERE book_id = %s ORDER BY created_at", (book["id"],))] == [2, 2]


# Calling back


def test_a_call_is_never_delivered_at_night():
    noon = datetime(2026, 12, 29, 6, 30, tzinfo=UTC)
    assert lifetime(noon, IST) == 4 * 3600
    assert lifetime(datetime(2026, 12, 29, 16, 15, tzinfo=UTC), IST) == 15 * 60  # a quarter to ten in the evening
    assert lifetime(datetime(2026, 12, 29, 17, 0, tzinfo=UTC), IST) == 0
    assert lifetime(noon, "America/New_York") == 4 * 3600


async def test_an_outage_costs_neither_a_call_nor_a_try(sarvam, new_client, phones, clock, query, env):  # noqa: F811
    env(CRON_SECRET="a-secret-for-this-test")
    c = await new_client(tz=IST)
    await c.post("/push/devices", json=device())
    s = await read(c, 1)
    await query("UPDATE reading_sessions SET created_at = %s WHERE id = %s", (clock.now, s["id"]))
    sarvam.chat_status = 500
    for _ in range(6):  # put away six times while nothing can be written
        await leave(c)
        await query("UPDATE hooks SET lease_until = NULL WHERE book_id = %s", (s["book_id"],))

    async def due():
        return (await query("SELECT sent, due_at FROM nudges WHERE user_id = %s", (c.user["id"],)))[0]
    clock.now = (await due())["due_at"]
    assert (await c.get("/nudges/run", **SCHEDULE)).json() == {"called": 0}
    row = await due()
    assert row["sent"] == 0 and row["due_at"] - clock.now > timedelta(hours=12)  # once a day, not every quarter of an hour
    sarvam.chat_status, sarvam.recap = 200, says(WHISTLE)
    clock.now = row["due_at"]
    assert (await c.get("/nudges/run", **SCHEDULE)).json() == {"called": 1}
    assert (await home(c))["question"] == WHISTLE


# What was promised to be deleted


async def test_the_schedule_deletes_what_is_past_its_day(new_client, sarvam, query, env, monkeypatch):  # noqa: F811
    env(CRON_SECRET="a-secret-for-this-test")
    c, sample, fresh = await new_client(), await new_client("demo"), await new_client("demo")
    book = (await c.post("/books", json={"title": "Meditations"})).json()["id"]
    await query("UPDATE users SET created_at = now() - INTERVAL '9 days' WHERE id = %s", (sample.user["id"],))
    for n, (found, age) in enumerate(((True, 30), (False, 30), (False, 1))):
        await query("INSERT INTO doubts (id, user_id, book_id, kind, question, answer, found, created_at) VALUES (%s, %s, %s, 'other', 'Q', 'A', %s, now() - %s * INTERVAL '1 day')", (f"{book}{n}", c.user["id"], book, found, age))
    await c.get("/nudges/run", **SCHEDULE)
    assert [r["id"] for r in await query("SELECT id FROM users WHERE id = ANY(%s)", ([sample.user["id"], fresh.user["id"]],))] == [fresh.user["id"]]
    assert sorted(r["id"][-1] for r in await query("SELECT id FROM doubts WHERE book_id = %s", (book,))) == ["0", "2"]

    async def broken():
        raise OSError
    monkeypatch.setattr(capture, "sweep", broken)
    assert (await c.get("/nudges/run", **SCHEDULE)).json() == {"called": 0}  # trouble here is nobody else's
    assert hooks_api.capture is capture


# Lumen's walls


async def test_a_name_is_from_later_only_if_it_was_not_met_before(database, query, new_client):
    slug = "pg-names"
    await query("INSERT INTO works (slug, title, author, lang, lens, sittings, words, source_url) VALUES (%s, 'T', 'A', 'en-IN', 'story', 3, 30, '') ON CONFLICT DO NOTHING", (slug,))
    for n, text in enumerate(("Elizabeth walked home.", "She met Wickham.", "Elizabeth and Wickham saw Lydia. Will you?"), 1):
        await query("INSERT INTO work_parts (slug, n, chapter_part, chapter_parts, pages, words) VALUES (%s, %s, 1, 1, %s, 10) ON CONFLICT DO NOTHING", (slug, n, json.dumps([[text], ["They will wait."]])))
    async with transaction() as conn:
        async def later_than(finished, name):  # noqa: F811
            return bool(await library.met_later(conn, slug, finished, {name}))
        assert [await later_than([1], n) for n in ("Elizabeth", "Wickham", "Lydia", "Will", "Shakespeare")] == [False, True, True, True, False]  # "Will" is there too: what it is, Prism tells from its lines
        assert await library.met_later(conn, slug, [1], {"Lydia", "Will"}) == {"Lydia": ["Elizabeth and Wickham saw Lydia."], "Will": ["Will you?"]}
        assert not await later_than([1, 2], "Wickham") and await later_than([], "Elizabeth")
        assert not await library.met_later(conn, STORY, range(1, 21), {"Roylott"}) and await library.met_later(conn, STORY, [], {"Roylott"})
        assert not await library.met_later(conn, STORY, range(1, 5), {"Holmes"})  # met in the first part, and in the last


async def test_after_a_tapped_line_even_the_same_page_is_later(sarvam, new_client):  # noqa: F811
    c = await new_client()
    await read(c, 1)
    _, _, seen, _ = await doubts._library_pages(c.user, STORY, "Who is he?", 2, [0, 0])
    assert seen == [1]
    _, _, seen, _ = await doubts._library_pages(c.user, STORY, "Who is he?", None, None)
    assert seen == [1]


async def test_lumens_room_stays_open_while_page_reading_is_down(sarvam, new_client, query, monkeypatch):  # noqa: F811
    c = await new_client()
    book = (await c.post("/books", json={"title": "Meditations"})).json()["id"]
    await query("INSERT INTO doubt_pages (id, user_id, book_id, page_no, sha256, position, remote_job_id, status) VALUES (%s, %s, %s, 4, 'x', 1, 'job', 'reading')", (f"p{book}", c.user["id"], book))

    async def down(*_):
        raise doubts.AppError(503, "sarvam_unavailable", "Down.", True)
    monkeypatch.setattr(doubts.docai, "status", down)
    r = await c.get(f"/books/{book}/doubts")
    assert (r.status_code, r.json()["reading"]) == (200, 1)
    await query("UPDATE doubt_pages SET created_at = now() - INTERVAL '10 minutes' WHERE id = %s", (f"p{book}",))
    assert ((r := (await c.get(f"/books/{book}/doubts")).json())["reading"], r["unreadable"]) == (0, [4])


