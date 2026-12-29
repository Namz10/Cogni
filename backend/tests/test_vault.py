"""Reviews, the Vault, export, leaving, and the demo from start to finish."""

import json
from datetime import timedelta

import pytest
from fake_sarvam import FakeSarvam
from test_loop import settle, start, tell  # noqa: F401

from app.clock import utcnow
from app.domain.review import question
from app.services import library, vault

SAID = "Difficult people cannot harm who I really am"


@pytest.fixture
def sarvam(monkeypatch, database):
    fake = FakeSarvam({})
    fake.patch(monkeypatch)
    return fake


@pytest.fixture
def later(monkeypatch):
    def run(days):
        at = utcnow() + timedelta(days=days)
        monkeypatch.setattr(vault, "utcnow", lambda: at)
    return run


async def sealed(start, **kw):  # noqa: F811
    c = await start(**kw)
    if kw.get("ideas") == ():
        await tell(c, SAID)
    await c.post(f"{c.at}/seal", json={"action_line": "Call Asha", "open_question": "Why be kind?"})
    return c


def test_questions_rotate():
    assert [question("Why?", n)[0] for n in range(5)] == ["what", "why", "example", "use", "what"]


async def test_review_of_a_proved_idea(start, sarvam, later, query):  # noqa: F811
    c = await sealed(start)
    assert (await c.get("/reviews/due")).json() == []
    idea = c.ideas[0]
    assert (await c.post(f"/reviews/{idea}", json={"text": "early"})).json()["error"]["code"] == "not_due"
    later(2)
    due = (await c.get("/reviews/due")).json()
    assert [(d["idea_id"], d["question"]) for d in due] == [(idea, "What about part 0?")] and "Idea one" not in json.dumps(due)
    sarvam.labels = {"Idea one": "absent"}
    r = [(await c.post(f"/reviews/{idea}", json={"text": "no clue"}, headers={"Idempotency-Key": "same-key"})).json() for _ in range(2)]
    assert r[0]["label"] == r[1]["label"] == "could_not_answer" and "quote" in r[0]["quote"] and r[0]["next_due_at"]
    assert [e["rating"] for e in await query("SELECT rating FROM review_events WHERE idea_id = %s", (idea,))] == [1]


async def test_the_reader_has_the_last_word_in_memory_too(start, sarvam, later, query):  # noqa: F811
    c = await sealed(start)
    later(2)
    idea, key = c.ideas[0], {"Idempotency-Key": "one-answer"}
    before = len((await c.get("/reviews/due")).json())
    sarvam.labels = {"Idea one": "absent"}
    assert (await c.post(f"/reviews/{idea}", json={"text": "she will go crazy"}, headers=key)).json()["label"] == "could_not_answer"
    mine = [(await c.post(f"/reviews/{idea}", json={"self_rating": "kept"}, headers=key)).json() for _ in range(2)]
    assert mine[0] == mine[1] and mine[0]["label"] == "recalled"
    assert [(e["verdict"], bool(e["previous_event_id"])) for e in await query("SELECT * FROM review_events WHERE idea_id = %s ORDER BY previous_event_id NULLS FIRST", (idea,))] == [
        ("could_not_answer", False), ("recalled", True)]
    alone = await sealed(start)  # someone who was judged right from the start is asked again on the same day
    sarvam.labels = {}
    assert (await alone.post(f"/reviews/{alone.ideas[0]}", json={"text": "she will go mad"})).json()["next_due_at"][:10] == mine[0]["next_due_at"][:10]
    assert len((await c.get("/reviews/due")).json()) == before - 1


async def test_review_easy_and_own_words(start, sarvam, later, query):  # noqa: F811
    c = await sealed(start)
    later(8)
    sarvam.nouls["retelling"] = 0.9  # gave a reason
    assert (await c.post(f"/reviews/{c.ideas[0]}", json={"text": "Because hands work together"})).json()["label"] == "recalled"
    assert (await query("SELECT rating FROM review_events WHERE idea_id = %s", (c.ideas[0],)))[0]["rating"] == 4

    d = await sealed(start, ideas=())
    sarvam.decisions.clear()
    own = (await d.get("/reviews/due")).json()[0]
    assert own["origin"] == "own_words"
    shown = (await d.post(f"/reviews/{own['idea_id']}", json={"text": "People can't hurt me"})).json()
    assert (shown["needs_self_rating"], shown["label"], shown["text"], shown["quote"]) == (True, None, SAID, None)
    assert sarvam.decisions == []  # never graded against a book it wasn't checked with
    assert (await d.post(f"/reviews/{own['idea_id']}", json={"self_rating": "kept"})).json()["next_due_at"]


async def test_review_works_with_sarvam_down(start, sarvam, later, env):  # noqa: F811
    c = await sealed(start)
    later(2)
    env(GLOBAL_DAILY_CAP_INR=0)
    r = (await c.post(f"/reviews/{c.ideas[0]}", json={"text": "my answer"})).json()
    assert (r["needs_self_rating"], r["text"]) == (True, "Idea one")
    assert (await c.post(f"/reviews/{c.ideas[0]}", json={"self_rating": "partly"})).json()["label"] == "partial"


async def test_vault_edit_promote_delete(start, sarvam, query):  # noqa: F811
    c = await sealed(start, ideas=[("Idea one", 3), ("Idea two", 1)])
    one, two = c.ideas
    assert {i["id"]: i["in_queue"] for i in (await c.get("/vault")).json()} == {one: True, two: False}  # finished without a retelling, so nothing is known to have slipped
    assert (await c.patch(f"/ideas/{two}", json={"in_queue": True})).json()["due_at"]
    sarvam.nouls["quote"] = 0.2
    assert (await c.patch(f"/ideas/{one}", json={"text": "Something the page never said"})).json()["error"]["code"] == "quote_does_not_support"
    sarvam.nouls["quote"] = 0.95
    assert (await c.patch(f"/ideas/{one}", json={"text": "A better wording of it"})).json()["text"] == "A better wording of it"
    other = await start()
    for r in (await other.patch(f"/ideas/{one}", json={"in_queue": False}), await other.delete(f"/ideas/{one}"), await other.post(f"/reviews/{one}", json={"text": "x"})):
        assert r.status_code == 404
    assert (await c.delete(f"/ideas/{one}")).status_code == 204
    assert [i["id"] for i in (await c.get("/vault")).json()] == [two]


async def test_export_markdown_frontmatter(start, sarvam, query):  # noqa: F811
    c = await sealed(start)
    assert "None" not in (await c.get("/export.md")).text
    await query("UPDATE reading_sessions SET takeaway = %s WHERE id = %s", (SAID, c.session["id"]))  # from before checks lost their closing sentence
    r = await c.get("/export.md")
    _, front, body = r.text.split("---\n", 2)
    fields = dict(line.split(": ", 1) for line in front.strip().splitlines())
    assert json.loads(fields["books"]) == ["Meditations"] and fields["ideas"] == "1" and "attachment" in r.headers["content-disposition"]
    assert "# Meditations" in body and SAID in body and "- [ ] Call Asha" in body and "Still wondering: Why be kind?" in body and "(p. 43)" in body


async def test_delete_me_wipes_all(start, sarvam, query):  # noqa: F811
    c = await sealed(start)
    owned = await query("""SELECT table_name FROM information_schema.columns WHERE table_schema = current_schema() AND column_name = 'user_id'""")
    by_session = await query("""SELECT table_name FROM information_schema.columns WHERE table_schema = current_schema() AND column_name = 'session_id'""")
    assert (await c.delete("/me")).status_code == 204
    assert (await c.get("/me")).status_code == 401
    for t in {r["table_name"] for r in owned}:
        assert await query(f"SELECT 1 FROM {t} WHERE user_id = %s", (c.user["id"],)) == [], t
    for t in {r["table_name"] for r in by_session}:
        assert await query(f"SELECT 1 FROM {t} WHERE session_id = %s", (c.session["id"],)) == [], t
    assert await query("SELECT 1 FROM idea_memory WHERE idea_id = ANY(%s)", (c.ideas,)) == []


async def test_demo_lifecycle(new_client, sarvam, later):
    """Everything a visitor can do, in order, with nothing prepared beyond the book's first part."""
    c = await new_client("demo")
    session = (await c.post("/library/speckled-band/1/finish")).json()
    c.at = f"/sessions/{session['id']}"
    await c.post(f"{c.at}/check", json={"wanted": True})
    ideas = library._work("speckled-band")["parts"][0]["ideas"]
    before = (await c.get(f"{c.at}/report")).json()
    assert before["items"] == [] and before["verified_pages"] == 2  # nothing is judged in advance
    sarvam.labels = {ideas[0]["text"]: "partial", ideas[1]["text"]: "contradicted"}
    await c.post(f"{c.at}/retell", json={"text": "Holmes ने Watson को जल्दी जगाया, a young lady had come"})
    assert (await settle(c))["state"] == "sealing"
    sealed_report = (await c.post(f"{c.at}/seal", json={"open_question": "Why be kind to them?"})).json()
    assert len(sealed_report["items"]) == len(ideas)
    assert (await c.get("/today")).json()["open_session"] is None
    later(3)
    due = (await c.get("/reviews/due")).json()
    assert due and (await c.post(f"/reviews/{due[0]['idea_id']}", json={"text": "People don't know better"})).status_code == 200
    assert "# The Speckled Band" in (await c.get("/export.md")).text
    assert (await c.get(f"{c.at}/trace")).json()["calls"]
