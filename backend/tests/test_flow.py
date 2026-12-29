"""From an empty schema: register, log pages over several days, read Today."""

import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import psycopg
import pytest

from app.db.migrate import migrate
from app.services import habit

T0 = datetime(2026, 12, 20, 5, 0, tzinfo=UTC)  # 10:30 IST


@pytest.fixture
def clock(monkeypatch):
    def set_to(at):
        monkeypatch.setattr(habit, "utcnow", lambda: at)
    set_to(T0)
    return set_to


async def add_book(c, **kw):
    r = await c.post("/books", json={"title": "Meditations", **kw})
    assert r.status_code == 201, r.text
    return r.json()


async def log(c, book, a, b, key=None, **kw):
    return await c.post("/sessions", json={"book_id": book["id"], "page_from": a, "page_to": b, **kw},
                        headers={"Idempotency-Key": key} if key else {})


async def test_migration_is_idempotent(database, test_url):
    assert migrate(test_url) == []


async def test_first_run_to_streak_and_today(new_client, clock):
    c = await new_client()
    empty = (await c.get("/today")).json()
    assert (empty["active_book"], empty["streak"]["days"], empty["due_ideas"], len(empty["heat"])) == (None, 0, [], 84)

    book = await add_book(c, total_pages=300)
    for i in range(5):
        clock(T0 + timedelta(days=i))
        r = await log(c, book, 1 + 10 * i, 10 + 10 * i)
        assert r.status_code == 201 and r.json()["state"] == "logged"
    assert r.json()["streak"] == {"days": 5, "rest_days": 1, "pages_today": 10, "floor_met": True, "goal_met": True, "rested": []}

    clock(T0 + timedelta(days=6))  # one day missed, paid for with the rest day
    t = (await c.get("/today")).json()
    assert (t["streak"]["days"], t["streak"]["rest_days"], t["streak"]["pages_today"]) == (5, 0, 0)
    assert (t["active_book"]["id"], t["next_page"], t["local_day"]) == (book["id"], 51, "2026-12-26")
    assert [d["pages"] for d in t["heat"][-7:]] == [10, 10, 10, 10, 10, 0, 0]


async def test_page_counting_replays_and_rereads(new_client, clock):
    c = await new_client()
    book = await add_book(c)
    first = await log(c, book, 41, 52, key="same-key-1")
    again = await log(c, book, 41, 52, key="same-key-1")
    assert (first.status_code, again.status_code) == (201, 200) and again.json() == first.json()
    overlap = (await log(c, book, 50, 60)).json()
    assert (overlap["pages_counted"], overlap["streak"]["pages_today"]) == (8, 20)
    clock(T0 + timedelta(days=1))
    reread = (await log(c, book, 41, 45)).json()
    assert (reread["pages_counted"], reread["is_reread"]) == (5, True)


async def test_logging_just_after_midnight_counts_for_the_day_before(new_client, clock):
    c = await new_client()
    clock(datetime(2026, 12, 24, 19, 0, tzinfo=UTC))  # 00:30 IST on the 25th
    assert (await log(c, await add_book(c), 1, 3)).json()["local_day"] == "2026-12-24"


async def test_session_keeps_the_lens_it_started_with(new_client, clock):
    c = await new_client()
    book = await add_book(c, lens="hunt", hunt_question="What is virtue?")
    s = (await log(c, book, 1, 3)).json()
    assert (s["lens"], s["hunt_question"]) == ("hunt", "What is virtue?")
    assert (await log(c, book, 4, 5, lens="story")).json()["hunt_question"] is None
    assert (await log(c, await add_book(c), 1, 3, lens="hunt")).json()["error"]["code"] == "hunt_question_required"


async def test_pages_beyond_the_book_are_refused(new_client, clock):
    c = await new_client()
    assert (await log(c, await add_book(c, total_pages=100), 95, 101)).json()["error"]["code"] == "page_beyond_book"


async def test_logging_works_without_sarvam(new_client, clock, env):
    c = await new_client()
    env(SARVAM_API_KEY="", GLOBAL_DAILY_CAP_INR=0)
    assert (await log(c, await add_book(c), 1, 3)).status_code == 201
    assert (await c.get("/today")).status_code == 200


async def test_a_sample_starts_empty_and_is_gone_after_a_day(new_client, query):
    c = await new_client("demo")
    assert c.user["is_demo"]
    assert (await c.post("/library/speckled-band/1/finish")).status_code == 201  # the first thing a visitor does
    assert (await c.get("/today")).json()["active_book"]["title"] == "The Speckled Band"
    # A day-old demo disappears with everything it owns when the next one starts.
    await query("UPDATE users SET created_at = now() - INTERVAL '25 hours' WHERE id = %s", (c.user["id"],))
    await new_client("demo")
    assert (await c.get("/today")).status_code == 401
    assert await query("SELECT 1 FROM books WHERE user_id = %s", (c.user["id"],)) == []


async def test_a_sample_becomes_an_account_with_everything_in_it(new_client, query):
    c, name = await new_client("demo"), f"आशा राव {uuid4().hex[:6]}"
    book = await add_book(c)
    await log(c, book, 1, 3)
    old = c.cookies.get("cogni_session")
    kept = await c.post("/auth/keep", json={"handle": f"  {name.upper()} ", "password": "long enough"})
    assert kept.status_code == 200 and (kept.json()["handle"], kept.json()["is_demo"], kept.json()["id"]) == (name, False, c.user["id"])
    assert c.cookies.get("cogni_session") != old
    assert (await c.post("/auth/keep", json={"handle": "again", "password": "long enough"})).json()["error"]["code"] == "not_a_sample"
    await query("UPDATE users SET created_at = now() - INTERVAL '25 hours' WHERE id = %s", (c.user["id"],))
    await new_client("demo")  # clears old samples away
    assert [b["id"] for b in (await c.get("/books")).json()] == [book["id"]]
    other = await new_client("demo")
    assert (await other.post("/auth/keep", json={"handle": name, "password": "long enough"})).json()["error"]["code"] == "handle_taken"
    back = await new_client(None)
    assert (await back.post("/auth/login", json={"handle": name.replace(" ", "  "), "password": "long enough"})).status_code == 200


async def test_wrong_pages_can_be_taken_back_until_something_is_made_of_them(new_client, query):
    c, other = await new_client(), await new_client()
    book = await add_book(c)
    wrong = (await log(c, book, 1, 900)).json()["id"]
    assert (await other.delete(f"/sessions/{wrong}")).status_code == 404
    assert (await c.delete(f"/sessions/{wrong}")).status_code == 204
    t = (await c.get("/today")).json()
    assert (t["next_page"], t["heat"][-1]["pages"]) == (1, 0)
    right = (await log(c, book, 1, 9)).json()["id"]
    await c.post(f"/sessions/{right}/check", json={"wanted": True})
    assert (await c.delete(f"/sessions/{right}")).status_code == 204  # the check was opened, and nothing was said yet
    right = (await log(c, book, 1, 9)).json()["id"]
    await query("UPDATE reading_sessions SET state = 'capturing' WHERE id = %s", (right,))
    assert (await c.delete(f"/sessions/{right}")).status_code == 409


async def test_a_book_of_their_own_is_finished_when_they_say_so(new_client):
    c, other = await new_client(), await new_client()
    book = await add_book(c)
    assert (await c.get(f"/books/{book['id']}/finished")).json() is None  # nothing read yet
    await log(c, book, 1, 9)
    done = (await c.get(f"/books/{book['id']}/finished")).json()
    assert (done["days"], done["ideas"]) == (1, 0)
    assert (await other.get(f"/books/{book['id']}/finished")).json() is None


async def test_a_book_goes_with_everything_done_with_it(new_client, query):
    c, other = await new_client(), await new_client()
    book, stays = await add_book(c), await add_book(c)
    await log(c, book, 1, 9)
    assert (await other.delete(f"/books/{book['id']}")).status_code == 404
    assert (await c.delete(f"/books/{book['id']}")).status_code == 204
    assert [b["id"] for b in (await c.get("/books")).json()] == [stays["id"]]
    assert await query("SELECT 1 FROM reading_sessions WHERE book_id = %s", (book["id"],)) == []


async def test_what_they_said_they_would_do_is_asked_once(new_client, query, clock):
    c = await new_client()
    did = (await log(c, await add_book(c), 1, 3)).json()["id"]
    assert (await c.post(f"/sessions/{did}/action", json={"done": True})).status_code == 404  # they said nothing
    await query("UPDATE reading_sessions SET action_line = 'Ask one more question' WHERE id = %s", (did,))
    assert (await c.post(f"/sessions/{did}/action", json={"done": True})).status_code == 204
    assert await query("SELECT action_done FROM reading_sessions WHERE id = %s", (did,)) == [{"action_done": True}]


async def seed_idea(query, user_id, book_id, session_id, idea_id, importance=3, in_queue=True):
    await query("""INSERT INTO ideas (id, user_id, book_id, session_id, text, origin, kind, importance, in_queue, cue, created_at)
                   VALUES (%s, %s, %s, %s, 'an idea', 'own_words', 'claim', %s, %s, 'What did hands stand for?', %s)""",
                (idea_id, user_id, book_id, session_id, importance, in_queue, T0))


async def test_today_shows_old_action_lines_and_due_ideas(new_client, clock, query):
    c = await new_client()
    book = await add_book(c)
    s = (await log(c, book, 1, 5)).json()
    await query("UPDATE reading_sessions SET action_line = 'Call Asha', state = 'sealed', sealed_at = now() WHERE id = %s", (s["id"],))
    uid = c.user["id"]
    await seed_idea(query, uid, book["id"], s["id"], f"q-{uid}")
    await seed_idea(query, uid, book["id"], s["id"], f"m-{uid}", importance=1, in_queue=False)
    await query("INSERT INTO review_events (id, idea_id, session_id, verdict, cued, rating, created_at, idempotency_key) VALUES (%s,%s,%s,'recalled',false,3,%s,%s)",
                (f"e-{uid}", f"q-{uid}", s["id"], T0, f"k-{uid}"))

    # Changing scheduler rebuilds idea_memory from the log alone.
    assert (await c.patch("/me", json={"scheduler": "ladder"})).status_code == 200
    ladder = await query("SELECT * FROM idea_memory WHERE idea_id = %s", (f"q-{uid}",))
    assert ladder[0]["due_at"] == T0 + timedelta(days=1)
    assert (await c.patch("/me", json={"scheduler": "fsrs"})).status_code == 200
    fsrs = await query("SELECT * FROM idea_memory WHERE idea_id = %s", (f"q-{uid}",))
    assert fsrs[0]["card_json"] == ladder[0]["card_json"] and fsrs[0]["due_at"] > ladder[0]["due_at"]
    await query("DELETE FROM idea_memory WHERE idea_id = %s", (f"q-{uid}",))
    await c.patch("/me", json={"scheduler": "ladder"})
    assert (await query("SELECT due_at FROM idea_memory WHERE idea_id = %s", (f"q-{uid}",)))[0]["due_at"] == ladder[0]["due_at"]

    clock(T0 + timedelta(days=4))
    assert (await c.get("/today")).json()["due_actions"] == []
    clock(T0 + timedelta(days=6))
    t = (await c.get("/today")).json()
    assert [a["action_line"] for a in t["due_actions"]] == ["Call Asha"]
    assert [i["id"] for i in t["due_ideas"]] == [f"q-{uid}"]  # the minor idea stays out
    assert "an idea" not in json.dumps(t)  # a cue is shown, never the answer


async def test_review_events_cannot_be_rewritten(new_client, clock, query):
    c = await new_client()
    book = await add_book(c)
    s = (await log(c, book, 1, 5)).json()
    uid = c.user["id"]
    await seed_idea(query, uid, book["id"], s["id"], f"i-{uid}")
    await query("INSERT INTO review_events (id, idea_id, session_id, verdict, cued, rating, idempotency_key) VALUES (%s,%s,%s,'absent',false,NULL,%s)",
                (f"e-{uid}", f"i-{uid}", s["id"], f"k-{uid}"))
    with pytest.raises(psycopg.errors.RaiseException):
        await query("UPDATE review_events SET rating = 4 WHERE id = %s", (f"e-{uid}",))
    await query("DELETE FROM users WHERE id = %s", (uid,))  # deleting an account still cascades
    assert await query("SELECT 1 FROM review_events WHERE id = %s", (f"e-{uid}",)) == []
