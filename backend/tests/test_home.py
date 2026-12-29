"""One rule for Home and the phone: they speak of the same book, and its question. And the questions written by hand."""

from datetime import timedelta

import pytest
from test_hooks import IST, STORY, WHISTLE, clock, device, home, leave, phones, read, sarvam, says  # noqa: F401
from test_loop import WAV, speak, start, tell  # noqa: F401
from test_scheduler import T0

from app.domain.planner import BookView, SessionView, plan_today
from app.services import library

BY_HAND = {"en-IN": "Why is the bed screwed to the floor?", "hi-IN": "पलंग ज़मीन से क्यों जड़ा हुआ है?", "page_no": 7, "quote": "It was clamped to the floor"}
RUN = {"headers": {"Authorization": "Bearer a-secret-for-this-test"}}


@pytest.fixture
def by_hand(sarvam, monkeypatch):  # noqa: F811
    """The first part of the story has a question written by hand, answered in part 4."""
    monkeypatch.setitem(library.parts_of(STORY)[0], "question", BY_HAND)


async def today(c):
    return (await c.get("/today")).json()


# Which book leads


def test_the_book_read_last_leads_for_as_long_as_the_phone_may_ask():
    def active(*books, read=()):
        sessions = [SessionView(b, b, (when := T0 - timedelta(days=d)).date(), when, 2) for b, d in read]
        return plan_today(today=T0.date(), now=T0, floor_pages=2, goal_pages=10, review_cap=3, books=books, sessions=sessions, ideas=[]).active_book_id

    def book(name, days, status="reading"):
        return BookView(name, status, T0 - timedelta(days=days), None)
    assert active(book("a", 9), book("b", 0), read=[("a", 2)]) == "a"
    assert active(book("a", 20), book("b", 0), read=[("a", 8)]) == "b"
    assert active(book("a", 3), book("b", 1)) == "b"
    assert active(book("a", 9, "paused"), book("b", 0), read=[("a", 2)]) == "b"
    assert active(book("a", 9), book("b", 1), read=[("a", 2), ("b", 0)]) == "b"


async def test_home_and_the_phone_speak_of_the_same_book(sarvam, new_client, phones, clock, query, env):  # noqa: F811
    env(CRON_SECRET="a-secret-for-this-test")
    c = await new_client(tz=IST)
    await c.post("/push/devices", json=device())
    s = await read(c, 1)
    await query("UPDATE reading_sessions SET created_at = %s WHERE id = %s", (clock.now, s["id"]))
    await c.post("/library/open", json={"ref": "kabuliwala"})
    sarvam.recap = says(WHISTLE)
    await leave(c)
    clock.now += timedelta(hours=2)
    assert (await c.get("/nudges/run", **RUN)).json() == {"called": 1}
    t = await today(c)
    assert (t["active_book"]["library_slug"], t["hook"]["question"]) == (STORY, WHISTLE)


async def test_a_book_let_go_costs_no_question(sarvam, new_client):  # noqa: F811
    c = await new_client()
    s = await read(c, 1)
    await c.patch(f"/books/{s['book_id']}", json={"status": "quit"})
    sarvam.chats.clear()
    await leave(c)
    assert sarvam.chats == []
    await c.patch(f"/books/{s['book_id']}", json={"status": "reading"})
    sarvam.recap = says(WHISTLE)
    await leave(c)
    assert (await home(c))["question"] == WHISTLE


# What the check on Home is really waiting for


async def test_home_says_how_far_a_check_is(start, sarvam, query):  # noqa: F811
    c = await start()
    await c.post(f"{c.at}/check", json={"wanted": True})

    async def left():
        s = (await today(c))["open_session"]
        return s["step"], s["book_title"]
    assert await left() == ("tell", "Meditations")
    await speak(c, WAV + b"clip")
    assert await left() == ("told", "Meditations")
    await query("UPDATE reading_sessions SET retold_at = NULL, state = 'retelling' WHERE id = %s", (c.session["id"],))
    await tell(c)
    assert (await left())[0] == "results"
    await query("DELETE FROM verdicts WHERE session_id = %s", (c.session["id"],))
    assert (await left())[0] == "kept"


async def test_a_skipped_check_is_marked_as_skipped(start, sarvam):  # noqa: F811
    c = await start(ideas=())
    assert (await today(c))["unchecked"]["declined"] is False  # only version 0 was never opened
    for wanted in (True, False):
        await c.post(f"{c.at}/check", json={"wanted": wanted})
    t = await today(c)
    assert t["open_session"] is None and t["unchecked"]["declined"] is True  # Home stays quiet, and Tell Tembo still offers it


# Reading a book again


async def test_a_second_reading_has_one_place_everywhere(sarvam, new_client, query):  # noqa: F811
    c, slug = await new_client(), "kabuliwala"

    async def place():
        t = await today(c)
        book = next(b for b in (await c.get("/books")).json() if b["library_slug"] == slug)
        assert t["active_book"]["last_page"] == book["last_page"] == (await c.post("/library/open", json={"ref": slug})).json()["last_page"]
        return t["next_page"]
    parts = len(library.parts_of(slug))
    book = (await read(c, 1, slug))["book_id"]
    sarvam.recap = says(WHISTLE)
    await leave(c)
    assert await query("SELECT 1 FROM hooks WHERE book_id = %s", (book,)) != []
    await read(c, parts, slug)
    assert await place() is None
    await read(c, 1, slug)
    assert await place() == 3 and await query("SELECT 1 FROM hooks WHERE book_id = %s", (book,)) == []  # the old questions were asked
    await read(c, 2, slug)
    await read(c, 1, slug)
    assert await place() == 5
    await read(c, parts, slug)
    assert await place() is None
    await read(c, parts, slug)  # only the last part once more
    assert await place() is None


async def test_a_finished_paper_book_starts_again_where_it_is_opened(new_client):
    c = await new_client()
    book = (await c.post("/books", json={"title": "Godan", "total_pages": 300})).json()["id"]

    async def log(a, b):
        assert (await c.post("/sessions", json={"book_id": book, "page_from": a, "page_to": b})).status_code == 201
        return (await today(c))["next_page"]
    assert await log(150, 200) == 201
    await c.patch(f"/books/{book}", json={"status": "finished"})
    assert await log(1, 10) == 11
    await c.patch(f"/books/{book}", json={"status": "finished"})
    await c.patch(f"/books/{book}", json={"status": "reading"})  # a slip, put right: nothing starts again
    assert (await today(c))["next_page"] == 11
    assert await log(5, 8) == 11


async def test_a_favourite_part_once_more_leaves_the_book_finished(new_client):
    c = await new_client()
    for n in range(1, 7):
        await c.post(f"/library/kabuliwala/{n}/finish")
    await c.post("/library/kabuliwala/2/finish")
    book = (await c.get("/books")).json()[0]
    assert (book["status"], book["last_page"]) == ("finished", book["total_pages"])
    await c.post("/library/kabuliwala/1/finish")  # from the beginning: a second reading
    book = (await c.get("/books")).json()[0]
    assert (book["status"], book["last_page"]) == ("reading", 2)


# Questions written by hand, and questions that are kept


async def test_a_question_written_by_hand_costs_nothing_and_is_answered_parts_later(by_hand, sarvam, new_client):  # noqa: F811
    c, hindi, tamil = await new_client(), await new_client(speak_lang="hi-IN"), await new_client(speak_lang="ta-IN")
    book = (await read(c, 1))["book_id"]
    sarvam.chats.clear()
    await leave(c)
    assert (await home(c))["question"] == BY_HAND["en-IN"] and sarvam.chats == []
    await read(hindi, 1)
    await leave(hindi)
    assert (await home(hindi))["question"] == BY_HAND["hi-IN"] and sarvam.chats == []
    await read(tamil, 1)
    await leave(tamil)
    assert sarvam.chats  # nobody wrote one in Tamil, so the writer does
    await c.post(f"/books/{book}/hook/seen", json={"after_page": 2, "n": 0, "guess": "So nobody moves it"})

    async def after(n):
        return (await c.get(f"/sessions/{(await read(c, n))['id']}/after")).json()["answered"]
    waiting = await after(2)
    assert (waiting["question"], waiting["quote"], waiting["guess"], waiting["still_open"]) == (BY_HAND["en-IN"], None, "So nobody moves it", True)
    assert await after(3) is None
    found = await after(4)
    assert (found["quote"], found["page_no"], found["guess"], found["still_open"]) == (BY_HAND["quote"], 7, "So nobody moves it", False)


async def test_their_own_question_comes_second(by_hand, sarvam, new_client, query):  # noqa: F811
    c = await new_client()
    s = await read(c, 1)
    await query("UPDATE reading_sessions SET open_question = 'Why did she leave so early?' WHERE id = %s", (s["id"],))
    await leave(c)
    assert (await query("SELECT picks FROM hooks WHERE book_id = %s", (s["book_id"],)))[0]["picks"][1]["question"] == "Why did she leave so early?"


@pytest.mark.parametrize("trouble", ["cap", "nothing good"])
async def test_a_good_question_survives_a_failed_rewrite(trouble, sarvam, new_client, query, env):  # noqa: F811
    c = await new_client()
    s = await read(c, 1)
    sarvam.recap = says(WHISTLE)
    await leave(c)
    if trouble == "cap":
        env(DAILY_USER_CAP_INR=0.0001)
    sarvam.recap = '{"questions": []}'
    await query("UPDATE reading_sessions SET open_question = 'Why did she leave so early?' WHERE id = %s", (s["id"],))
    await leave(c)
    row = (await query("SELECT * FROM hooks WHERE book_id = %s", (s["book_id"],)))[0]
    assert (await home(c))["question"] == WHISTLE and row["lease_until"] is None and row["made"] == (1 if trouble == "cap" else 2)


async def test_a_newer_question_of_their_own_replaces_the_older(sarvam, new_client, query):  # noqa: F811
    c = await new_client()
    s = await read(c, 1)
    sarvam.recap = '{"questions": []}'
    for own in ("Who is she?", "Why did she leave so early?"):
        await query("UPDATE reading_sessions SET open_question = %s WHERE id = %s", (own, s["id"]))
        await leave(c)
        assert (await home(c))["question"] == own
    sarvam.recap = says(WHISTLE)
    await query("UPDATE reading_sessions SET open_question = 'And who drove her?' WHERE id = %s", (s["id"],))
    await leave(c)
    assert (await home(c))["question"] == WHISTLE


def test_every_part_that_comes_with_cogni_has_its_question():
    for work in library._works():
        parts = library.parts_of(work)
        for n, part in enumerate(parts[:-1], 1):
            q = part["question"]
            assert q["en-IN"].endswith("?") and q["hi-IN"].endswith("?"), (work, n)
            if q["page_no"] is None:
                continue  # one to turn over in the mind: no line settles it
            assert q["page_no"] > n * 2, (work, n)
            answer = parts[(q["page_no"] - 1) // 2]["pages"][(q["page_no"] - 1) % 2]
            assert q["quote"] in " ".join(answer), (work, n)
        assert "question" not in parts[-1]


async def test_who_only_looked_ahead_can_take_it_back(new_client):
    c = await new_client()
    first = (await c.post("/library/kabuliwala/1/finish")).json()["id"]
    assert (await c.get(f"/sessions/{first}/after")).json()["skipped"] is False
    assert (await c.delete(f"/sessions/{first}")).status_code == 409  # read is read
    last = (await c.post("/library/kabuliwala/6/finish")).json()["id"]
    after = (await c.get(f"/sessions/{last}/after")).json()
    assert after["skipped"] is True and after["finished"] is None  # four parts are still unread
    assert (await c.delete(f"/sessions/{last}")).status_code == 204
    book = (await c.get("/books")).json()[0]
    assert (book["status"], book["last_page"]) == ("reading", 2)
