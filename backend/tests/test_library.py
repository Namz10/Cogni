"""Phase 3.1: reading inside Cogni, and links between books. Only Sarvam's servers are fake."""

import json

import pytest
from fake_sarvam import FakeSarvam

from app.agents import student
from app.domain.sittings import pages_of, sitting_at
from app.domain.verifier import verify_quote
from app.services import library


@pytest.fixture
def sarvam(monkeypatch, database):
    fake = FakeSarvam({})
    fake.patch(monkeypatch)
    return fake


async def settle(c, at):
    for _ in range(8):
        s = (await c.get(f"{at}/status")).json()
        if s["step"] not in ("transcribing", "judging", "student_thinking"):
            return s
    raise AssertionError(s)


async def read_and_seal(c, slug, sitting, takeaway="I want to remember how carefully people were watched here."):
    r = await c.post(f"/library/{slug}/{sitting}/finish")
    assert r.status_code == 201, r.text
    at = f"/sessions/{r.json()['id']}"
    assert (await c.post(f"{at}/retell", json={"text": "I remember most of what happened in this part of the story."})).status_code == 200
    if (await settle(c, at))["state"] == "probing":
        await c.post(f"{at}/student/stop")
    sealed = await c.post(f"{at}/seal", json={"takeaway": takeaway})
    assert sealed.status_code == 200, sealed.text
    return sealed.json()


def test_sittings_and_pages_agree():
    assert [pages_of(n) for n in (1, 2, 3)] == [(1, 2), (3, 4), (5, 6)]
    assert all(sitting_at(p) == n for n in range(1, 30) for p in pages_of(n))


@pytest.mark.parametrize("slug", library.ORDER)
def test_every_saved_idea_is_still_proved_by_its_page(slug):
    work = library._work(slug)
    for n, part in enumerate(work["parts"], 1):
        first, last = pages_of(n)
        assert len(part["pages"]) == 2 and all(part["pages"])
        assert part["ideas"], f"{slug} {n} has nothing to check a retelling against"
        for i in part["ideas"]:
            assert first <= i["page_no"] <= last
            assert verify_quote(i["quote"], "\n\n".join(part["pages"][i["page_no"] - first])).ok, i["quote"]


async def test_a_new_reader_can_read_retell_and_seal_without_a_book(sarvam, new_client):
    c = await new_client()
    shelf = (await c.get("/library")).json()
    assert [b["slug"] for b in shelf] == list(library.ORDER) and all(b["done"] == [] for b in shelf)
    text = (await c.get("/library/kabuliwala/1")).json()
    assert text["page_from"] == 1 and text["pages"][0][0].startswith("My five years' old daughter Mini")
    assert "ideas" not in text  # reading must not show what will be checked

    first = await c.post("/library/kabuliwala/1/finish", headers={"Idempotency-Key": "close-the-book"})
    again = await c.post("/library/kabuliwala/1/finish", headers={"Idempotency-Key": "close-the-book"})
    assert (first.status_code, again.status_code) == (201, 200) and first.json()["id"] == again.json()["id"]
    assert first.json()["streak"] == {"days": 1, "rest_days": 0, "pages_today": 2, "floor_met": True, "goal_met": False}
    assert sarvam.parse_calls == 0 and not sarvam.chats and not sarvam.decisions  # closing the book costs nothing

    at = f"/sessions/{first.json()['id']}"
    await c.post(f"{at}/retell", json={"text": "Mini talks all day and is scared of the Cabuliwallah."})
    await settle(c, at)
    report = (await c.get(f"{at}/report")).json()
    assert report["items"] and report["library"] == {"slug": "kabuliwala", "sitting": 1, "sittings": 6} and report["verified_pages"] == 2

    today = (await c.get("/today")).json()
    assert today["active_book"]["library_slug"] == "kabuliwala" and today["active_book"]["last_page"] == 2 and today["next_page"] == 3
    assert next(b for b in (await c.get("/library")).json() if b["slug"] == "kabuliwala")["done"] == [1]


async def test_one_book_per_library_work_and_no_page_after_the_last(sarvam, new_client):
    c = await new_client()
    for n in (1, 2):
        await c.post(f"/library/kabuliwala/{n}/finish")
    books = (await c.get("/books")).json()
    assert len(books) == 1 and books[0]["total_pages"] == 12
    await c.post("/library/kabuliwala/6/finish")
    assert (await c.get("/today")).json()["next_page"] is None


async def test_library_refuses_what_is_not_there(new_client):
    c, stranger = await new_client(), await new_client(kind=None)
    for path in ("/library/nope/1", "/library/kabuliwala/0", "/library/kabuliwala/7", "/library/..%2Fdemo/1"):
        assert (await c.get(path)).status_code in (404, 422)
    assert (await stranger.get("/library")).status_code == 401
    assert (await stranger.get("/library/kabuliwala/1")).status_code == 401


async def test_spark_links_to_another_book_only(sarvam, new_client):
    c, other = await new_client(), await new_client()
    await read_and_seal(other, "speckled-band", 1)  # someone else's ideas must never appear
    first = await read_and_seal(c, "speckled-band", 1)
    assert first["spark"] is None and not any("Earlier:" in json.dumps(b) for b in sarvam.chats)  # nothing to link to yet
    await read_and_seal(c, "speckled-band", 2)
    sarvam.link = {"today": 1, "earlier": 1, "relation": "disagrees", "line": "One trusts what people say; the other checks."}
    linked = await read_and_seal(c, "kabuliwala", 1)
    assert linked["spark"]["book_title"] == "The Speckled Band" and linked["spark"]["relation"] == "disagrees"


async def test_spark_needs_prism_to_agree_and_real_ideas(sarvam, new_client):
    c = await new_client()
    await read_and_seal(c, "speckled-band", 1)
    await read_and_seal(c, "speckled-band", 2)
    sarvam.link = {"today": 1, "earlier": 99, "relation": "agrees", "line": "Made up."}
    assert (await read_and_seal(c, "kabuliwala", 1))["spark"] is None
    sarvam.link, sarvam.nouls["first"] = {"today": 1, "earlier": 1, "relation": "agrees", "line": "They share a word."}, 0.4
    assert (await read_and_seal(c, "kabuliwala", 2))["spark"] is None


async def test_the_student_never_speaks_of_its_instructions(sarvam, new_client):
    """Seen live: "current_cue पूछ रहा है कि..." """
    sarvam.labels = {"Idea": "absent"}
    sarvam.student = {"understanding": "You said a lot.", "question": "But the current_cue asks what happened next?"}
    c = await new_client()
    at = f"/sessions/{(await c.post('/library/kabuliwala/1/finish')).json()['id']}"
    await c.post(f"{at}/retell", json={"text": "I don't remember very much of this part, honestly."})
    assert (await settle(c, at))["step"] == "your_turn"
    asked = (await c.get(f"{at}/report")).json()["questions"][0]
    assert "cue" not in asked["question"] and asked["understanding"] is None and len(sarvam.student_requests) == 2


def test_machinery_words():
    assert all(student._MACHINERY.search(t) for t in ("current_cue पूछ रहा है", "the Current Cue", "reader_utterances says", "this JSON"))
    assert not any(student._MACHINERY.search(t) for t in ("Why did they rescue her?", "क्या वह बचाव था?", "What did the barbecue mean?"))
