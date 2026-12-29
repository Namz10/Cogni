"""Any free book by name: finding it, cutting it into parts, and preparing them ahead of the reader. Only Sarvam and the mirror are fake."""

import asyncio
import re

import httpx
import pytest
from fake_sarvam import FakeSarvam, idea, tool_calls

from app.domain.bookcut import chapters, cut, label
from app.domain.text import spoken_language
from app.services import fetcher, finder, library

SENTENCE = "The old captain counted the lamps along the harbour wall and wrote down every ship that failed to come home."
FULL = " ".join([SENTENCE] * 8)


def page(body, header="Title: A Book"):
    return f'<html><head><title>x</title></head><body><section id="pg-header">{header}</section>{body}<section id="pg-footer">licence words</section><p>Report issues to a mirror</p></body></html>'


def chapter(name, paragraphs=6):
    return f"<h2>{name}</h2>" + f"<p>{FULL}</p>" * paragraphs


BOOK = page("<h1>A Book</h1><h2>PREFACE</h2><p>" + "The captain dies at the end, says the critic. " * 20 + "</p>" + chapter("CHAPTER I.") + chapter("CHAPTER II. THE LAMP", 7) + "<h2>FOOTNOTES</h2><p>" + "A note. " * 60 + "</p>")


@pytest.fixture
def sarvam(monkeypatch, database):
    fake = FakeSarvam({})
    fake.patch(monkeypatch)
    return fake


@pytest.fixture
def mirror(monkeypatch):
    seen = {"html": BOOK, "status": 200, "asked": []}

    def answer(request):
        seen["asked"].append(request)
        status = seen["status"](request) if callable(seen["status"]) else seen["status"]
        return httpx.Response(status, text=seen["html"], headers={"Location": "https://elsewhere.example/"})
    monkeypatch.setattr(fetcher, "new_client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(answer), headers=fetcher.WHO, follow_redirects=False))
    return seen


def test_introductions_and_notes_never_reach_the_reader():
    parts = cut(chapters(BOOK))
    text = " ".join(p for part in parts for pg in part.pages for p in pg)
    assert "critic" not in text and "A note" not in text and "licence" not in text and "mirror" not in text
    assert [(p.chapter, p.chapter_part, p.chapter_parts) for p in parts] == [("Chapter I", 1, 2), ("Chapter I", 2, 2), ("Chapter II. The Lamp", 1, 2), ("Chapter II. The Lamp", 2, 2)]
    assert all(pg for part in parts for pg in part.pages)


def test_a_story_under_the_contents_is_kept():
    html = page(f"<h1>Tales</h1><h2>Contents</h2><h2>I. A SCANDAL</h2><h3>I.</h3><p>First words of it. {FULL}</p><h3>II.</h3><p>{FULL}</p><h2>II. THE LEAGUE</h2><p>{FULL}</p>")
    assert cut(chapters(html))[0].pages[0][0].startswith("First words")


def test_later_parts_of_an_introduction_go_too():
    html = page(f"<h2>INTRODUCTION</h2><h3>I.</h3><p>Critic one. {FULL}</p><h3>II.</h3><p>Critic two. {FULL}</p><h3>1</h3><p>{FULL}</p>" + chapter("2"))
    assert "Critic" not in str(cut(chapters(html)))


def test_a_prologue_and_poems_are_kept():
    html = page(f"<h2>PREFACE</h2><p>{FULL}</p><h2>PROLOGUE</h2><p>Before it all. {FULL}</p><h2>CHAPTER I</h2><p>One line<br/>and another</p>" + f"<p>{FULL}</p>" * 9)
    got = chapters(html)
    assert got[0][0] == "PROLOGUE" and got[1][1][0] == "One line\nand another"


def test_no_words_are_lost():
    body = "".join(f"<p>word{n} {FULL}</p>" for n in range(40))
    text = " ".join(p for part in cut(chapters(page(f"<h2>CHAPTER I</h2>{body}"))) for pg in part.pages for p in pg)
    assert len(text.split()) == 40 * (len(FULL.split()) + 1) and all(f"word{n} " in text for n in range(40))


def test_labels_read_like_chapter_names():
    assert label("PRIDE AND PREJUDICE · CHAPTER XIV.") == "Chapter XIV"
    assert label("CHAPTER TWO · IV") == "Chapter Two, IV"
    assert label("II. THE LADY OF THE LAMP") == "II. The Lady of the Lamp"
    assert label("") is None


async def close_and_check(c, ref, n):
    closed = await c.post(f"/library/{ref}/{n}/finish")
    assert closed.status_code == 201 and closed.json()["state"] == "logged"
    r = await c.post(f"/sessions/{closed.json()['id']}/check", json={"wanted": True})
    assert r.status_code == 200, r.text
    return r.json()["state"]


async def test_find_open_read_and_check_a_free_book(sarvam, mirror, new_client):
    c = await new_client()
    found = (await c.post("/library/find", json={"title": "pride and prejudce", "author": "jane austin"})).json()
    assert found["matches"][0]["ref"].startswith("pg-") and found["matches"][0]["title"] == "Pride and Prejudice" and not found["protected"]
    assert not sarvam.chats and not mirror["asked"]  # looking costs nothing and fetches nothing
    ref = found["matches"][0]["ref"]
    book = await c.post("/library/open", json={"ref": ref})
    assert book.status_code == 201 and book.json()["library_slug"] == ref and book.json()["total_pages"] == 8
    assert mirror["asked"][0].url.host == "mirror.cs.odu.edu" and "Cogni" in mirror["asked"][0].headers["User-Agent"]

    first = (await c.get(f"/library/{ref}/1")).json()
    assert first["place"] == {"chapter": "Chapter I", "chapter_part": 1, "chapter_parts": 2} and first["sittings"] == 4 and "prepared" not in first
    quote = "wrote down every ship that failed to come home"
    sarvam.script = [tool_calls(("propose_ideas", {"ideas": [idea(quote, 1, "The captain noted each lost ship"), idea("The old captain counted the lamps", 2, "A captain counted some lamps"),
                                                             idea("counted the lamps along the harbour wall", 1, "There were lamps on a wall")]}))]
    assert await close_and_check(c, ref, 1) == "retelling"  # the reader was quicker than the preparation

    asked = len(sarvam.chats)
    other = await new_client()
    await other.post("/library/open", json={"ref": ref})
    assert await close_and_check(other, ref, 1) == "retelling"
    assert len(sarvam.chats) == asked and len(mirror["asked"]) == 1  # fetched once, prepared once, shared by all

    mine = next(b for b in (await c.get("/library")).json() if b["slug"] == ref)
    assert mine["added"] and mine["done"] == [1] and mine["next_sitting"] == 2 and mine["next_place"] == {"chapter": "Chapter I", "chapter_part": 2, "chapter_parts": 2}
    assert (await c.get("/today")).json()["next_page"] == 3


async def test_opening_a_part_prepares_the_next_two_once(sarvam, mirror, new_client, query):
    c = await new_client()
    await query("DELETE FROM works")
    await c.post("/library/open", json={"ref": "pg-84"})
    found = [[idea(q, page, f"Something {q} says") for q in ("The old captain counted the lamps", "along the harbour wall and wrote down", "ship that failed to come home")] for page in (1, 3, 5)]
    sarvam.script = [tool_calls(("propose_ideas", {"ideas": i})) if step == 0 else tool_calls(("commit_ideas", {})) for i in found for step in (0, 1)]
    ready = "SELECT n FROM work_parts WHERE slug = 'pg-84' AND prepared IS NOT NULL ORDER BY n"
    await c.post("/library/pg-84/1/prepare")
    assert [r["n"] for r in await query(ready)] == [1, 2, 3]
    calls = len(sarvam.chats)
    await c.post("/library/pg-84/1/prepare")
    assert len(sarvam.chats) == calls
    sarvam.script = [tool_calls(("propose_ideas", {"ideas": [{**i, "page": 7} for i in found[0]]}))]
    await asyncio.gather(*(c.post("/library/pg-84/4/prepare") for _ in range(4)))
    assert len(sarvam.chats) == calls + 2 and [r["n"] for r in await query(ready)] == [1, 2, 3, 4]  # four readers at once, prepared once


async def test_when_sarvam_is_down_the_pages_count_and_the_check_can_be_tried_again(sarvam, mirror, new_client, query, monkeypatch):
    monkeypatch.setattr(library, "WAIT_SECONDS", 0.5)
    c = await new_client()
    await query("DELETE FROM works")
    await c.post("/library/open", json={"ref": "pg-84"})
    sarvam.chat_status = 500
    assert (await c.get("/library/pg-84/1")).status_code == 200
    closed = (await c.post("/library/pg-84/1/finish")).json()
    assert closed["streak"]["pages_today"] == 2  # reading always counts
    r = await c.post(f"/sessions/{closed['id']}/check", json={"wanted": True})
    assert r.status_code == 503 and r.json()["error"] == {"code": "part_not_ready", "message": r.json()["error"]["message"], "retryable": True}
    monkeypatch.setattr(library, "WAIT_SECONDS", 20)
    sarvam.chat_status = 200
    sarvam.script = [tool_calls(("propose_ideas", {"ideas": [idea("The old captain counted the lamps", 3, "A captain counted some lamps")]}))]
    assert await close_and_check(c, "pg-84", 2) == "retelling"
    assert (await query("SELECT attempts FROM work_parts WHERE slug = 'pg-84' AND n = 1"))[0]["attempts"] == 0  # an outage is not the book's fault


async def test_a_part_that_gives_nothing_is_not_tried_for_ever(sarvam, mirror, new_client, query, monkeypatch):
    c = await new_client()
    await query("DELETE FROM works")
    await c.post("/library/open", json={"ref": "pg-84"})
    monkeypatch.setattr(library.asyncio, "sleep", lambda _: _nothing())
    assert await close_and_check(c, "pg-84", 1) == "logged"
    assert len(sarvam.chats) <= 2 * library.MAX_ATTEMPTS * 2


async def _nothing():
    pass


async def test_nobody_signed_out_can_fetch_or_prepare(new_client):
    stranger = await new_client(kind=None)
    for path, body in (("find", {"title": "x"}), ("open", {"ref": "pg-84"}), ("pg-84/1/prepare", None)):
        assert (await stranger.post(f"/library/{path}", json=body)).status_code == 401


async def test_a_spent_allowance_still_counts_the_pages(sarvam, mirror, new_client, query, env):
    c = await new_client()
    await query("DELETE FROM works")
    await c.post("/library/open", json={"ref": "pg-84"})
    env(DAILY_USER_CAP_INR=0.0001)
    s = (await c.post("/library/pg-84/1/finish")).json()
    r = await c.post(f"/sessions/{s['id']}/check", json={"wanted": True})
    assert r.status_code == 402 and "checked tomorrow" in r.json()["error"]["message"]  # said before they talk for two minutes, not after
    t = (await c.get("/today")).json()
    assert (t["streak"]["pages_today"], t["open_session"], t["unchecked"]["id"]) == (2, None, s["id"])
    env(DAILY_USER_CAP_INR=15)
    sarvam.script = [tool_calls(("propose_ideas", {"ideas": [idea("The old captain counted the lamps", 1, "A captain counted some lamps")]}))]
    # A reading marked as checked by an earlier version, with nothing to check it against, gets its ideas as well.
    await query("UPDATE reading_sessions SET verified_pages = 2 WHERE id = %s", (s["id"],))
    assert (await c.post(f"/sessions/{s['id']}/check", json={"wanted": True})).json()["state"] == "retelling"


async def test_words_said_when_the_allowance_is_spent_are_kept(sarvam, mirror, new_client, query, env):
    c = await new_client()
    await query("DELETE FROM works")
    await c.post("/library/open", json={"ref": "pg-84"})
    s = (await c.post("/library/pg-84/1/finish")).json()
    env(DAILY_USER_CAP_INR=0.0001)
    assert (await c.post(f"/sessions/{s['id']}/retell", json={"text": "A captain counted lamps."})).json()["state"] == "sealing"
    r = (await c.get(f"/sessions/{s['id']}/report")).json()
    assert (r["transcript"], r["items"], r["verified_pages"]) == ("A captain counted lamps.", [], 0)


async def test_books_that_are_not_free_are_said_so(sarvam, mirror, new_client):
    c = await new_client()
    sarvam.recap = "I don't know that one"  # the AI is no help, which must not matter
    assert (await c.post("/library/find", json={"title": "Atomic Habits", "author": "James Clear"})).json() == {"matches": [], "protected": False}
    assert (await c.post("/library/find", json={"title": "The Mysterious Affair at Styles", "author": "Agatha Christie"})).json() == {"matches": [], "protected": True}
    assert (await c.post("/library/open", json={"ref": "pg-863"})).status_code == 404  # nor by its number
    for ref in ("pg-", "pg-99999999", "nope", "../demo"):
        assert (await c.post("/library/open", json={"ref": ref})).status_code in (404, 422)
    mirror["html"] = page(chapter("CHAPTER I"), "This is a COPYRIGHTED Project Gutenberg eBook")
    assert (await c.post("/library/open", json={"ref": "pg-1400"})).json()["error"]["code"] == "book_protected"


async def test_the_ai_only_corrects_the_search(sarvam, new_client):
    c = await new_client()
    sarvam.recap = '```json {"english_title": "Crime and Punishment", "english_author": "Fyodor Dostoevsky", "original_title": "x", "original_author": "y", "original_language": "ru"} ```'
    assert (await c.post("/library/find", json={"title": "Prestuplenie i nakazanie", "author": None})).json()["matches"][0]["title"] == "Crime and Punishment"
    sarvam.recap = '{"english_title": "A Book That Never Was At All", "english_author": "Nobody Whatsoever", "original_title": "", "original_author": "", "original_language": "en"}'
    assert (await c.post("/library/find", json={"title": "zzqx vorpal", "author": None})).json()["matches"] == []
    assert (await c.post("/library/find", json={"title": "Kabuliwala", "author": "Tagore"})).json()["matches"][0]["ref"] == "kabuliwala"  # we already have it


async def test_the_second_mirror_is_tried_and_redirects_are_not_followed(sarvam, mirror, new_client, query):
    c = await new_client()
    await query("DELETE FROM works")
    mirror["status"] = lambda r: 302 if "odu" in r.url.host else 200
    assert (await c.post("/library/open", json={"ref": "pg-84"})).status_code == 201
    assert [r.url.host for r in mirror["asked"]] == ["mirror.cs.odu.edu", "gutenberg.pglaf.org"]
    mirror["status"] = 500
    assert (await c.post("/library/open", json={"ref": "pg-1400"})).json()["error"]["code"] == "book_unreachable"


async def test_new_books_are_limited_each_day(sarvam, mirror, new_client, query):
    sample = await new_client("demo")
    assert (await sample.post("/library/open", json={"ref": "pg-84"})).status_code == 201
    assert (await sample.post("/library/open", json={"ref": "pg-1342"})).status_code == 429
    assert (await sample.post("/library/open", json={"ref": "kabuliwala"})).status_code == 201  # Cogni's own are always open


# Classics in Indian languages, whose whole text ships with Cogni


def test_every_classic_opens_whole_and_is_free_in_india():
    classics = finder.classics()
    assert len({c["slug"] for c in classics}) == len(classics) >= 20 and len({c["lang"] for c in classics}) >= 8
    for c in classics:
        work, parts = finder.open_classic(c["slug"])
        text = " ".join(p for part in parts for page in part.pages for p in page)
        assert parts and all(page for part in parts for page in part.pages), c["slug"]
        assert spoken_language(text, c["lang"]) == c["lang"], c["slug"]
        assert max(part.words for part in parts) < 900, c["slug"]
        assert not re.search(r"https?:|</|Public domain|\[\[|\{\{", text), c["slug"]
        assert work["source_url"].split("/")[2].endswith(".wikisource.org") and work["lang"] == c["lang"]


@pytest.mark.parametrize(("title", "author", "slug"), [
    ("Nirmala", None, "ws-hi-nirmala"), ("निर्मला", "प्रेमचंद", "ws-hi-nirmala"), ("godan", "premchand", "ws-hi-godaan"), ("Anandamath", "Bankim Chandra", "ws-bn-anandamath"),
    ("ponniyin selvan", "Kalki", "ws-ta-ponniyin-selvan"), ("kanyashulkam", None, "ws-te-kanyasulkam"), ("ഇന്ദുലേഖ", None, "ws-ml-indulekha")])
def test_a_classic_is_found_in_its_own_script_or_in_english_letters(title, author, slug):
    assert finder.search_classics(title, author)[0]["slug"] == slug


def test_a_classic_is_never_offered_for_someone_elses_book():
    assert finder.search_classics("Nirmala", "Paulo Coelho") == [] and finder.search_classics("The Alchemist", None) == []
    assert finder.open_classic("../english") is None and finder.open_classic("ws-hi-nothing") is None


async def test_open_and_read_a_classic_without_asking_any_other_site(sarvam, mirror, new_client):
    client = await new_client()
    listed = (await client.get("/classics")).json()
    assert {"ref": "ws-hi-nirmala", "title": "निर्मला", "author": "प्रेमचंद", "lang": "hi-IN", "source": "wikisource"} in listed
    found = (await client.post("/library/find", json={"title": "Nirmala", "author": "Premchand"})).json()
    assert found["matches"][0]["ref"] == "ws-hi-nirmala"
    book = (await client.post("/library/open", json={"ref": "ws-hi-nirmala"})).json()
    assert book["title"] == "निर्मला" and book["book_lang"] == "hi-IN"
    page = (await client.get("/library/ws-hi-nirmala/1")).json()
    assert page["pages"][0][0].startswith("यों तो बाबू उदयभानुलाल") and mirror["asked"] == []
    assert (await client.get("/library/ws-hi-nirmala/9999")).status_code == 404
