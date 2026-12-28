"""Ask Jugnu: answers from the pages that were read, and never a word about the rest. Real routes and Postgres; only Sarvam's servers are fake."""

import json
import re
import secrets
from pathlib import Path

import pytest
from fake_sarvam import FakeSarvam
from test_capture import photo
from test_talks import CHECKING, TALKING, WAV, imports

from app.agents import jugnu
from app.domain.passages import names_in, passages, unknown_names
from app.domain.text import spoken_language
from app.sarvam import embeddings
from app.services import library

APP = Path(__file__).parents[1] / "app"
STORY = "speckled-band"


@pytest.fixture
def sarvam(monkeypatch, database):
    fake = FakeSarvam({1: "The lamp in the harbour went out before the captain came home that night.", 2: "Nobody asked him why, and he never said a word about it."})
    fake.patch(monkeypatch)
    return fake


async def open_story(c, *done, slug=STORY):
    book = (await c.post("/library/open", json={"ref": slug})).json()
    for n in done:
        assert (await c.post(f"/library/{slug}/{n}/finish?unchecked=true")).status_code == 201
    return f"/books/{book['id']}/doubts"


async def ask(c, at, question="What does this mean?", **where):
    r = await c.post(at, json={"question": question, **where})
    assert r.status_code == 201, r.text
    return r.json()


def text_of(n, slug=STORY):
    return [p for page in library.parts_of(slug)[n - 1]["pages"] for p in page]


# The wall


def test_jugnu_reaches_neither_axo_nor_what_the_check_found():
    assert not imports("app.agents.jugnu") & (set(CHECKING) | set(TALKING))
    for module in TALKING:
        assert not imports(module) & {"app.services.doubts", "app.agents.jugnu", "app.db.repos.doubts", "app.api.doubts"}
    queries = (APP / "db/repos/doubts.py").read_text(encoding="utf-8")
    tables = set(re.findall(r"(?:FROM|JOIN|INTO|UPDATE) ([a-z_]+)", queries))
    assert tables <= {"doubts", "doubt_pages", "part_vectors", "work_parts", "page_assets", "reading_sessions", "unnest", "now"}
    assert not re.search(r"ideas|verdicts|utterances|takeaway|recap", queries)


async def test_nothing_about_the_reader_or_the_books_name_is_sent(sarvam, new_client, query):
    c = await new_client()
    at = await open_story(c, 1, 2, 3)
    book = at.split("/")[2]
    await query("UPDATE reading_sessions SET takeaway = 'ZEBRA1', open_question = 'ZEBRA2', recap = 'ZEBRA3' WHERE book_id = %s", (book,))
    await query("UPDATE ideas SET text = 'ZEBRA4', cue = 'ZEBRA5' WHERE book_id = %s", (book,))
    await query("INSERT INTO utterances (id, session_id, role, seq, text, input) SELECT %s, id, 'reader', 0, 'ZEBRA6', 'typed' FROM reading_sessions WHERE book_id = %s LIMIT 1", (secrets.token_hex(8), book))
    before = len(sarvam.decisions)
    await ask(c, at)
    sent = json.dumps([sarvam.doubts, sarvam.decisions[before:], sarvam.embedded])
    assert "ZEBRA" not in sent and "Conan Doyle" not in sent and c.user["handle"] not in sent
    assert "Speckled Band" not in json.dumps(sarvam.doubts)


# Only what was read


async def test_only_finished_parts_are_sent(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1, 2)
    said = await ask(c, at)
    sent = sarvam.doubts[0]["messages"][1]["content"]
    assert text_of(1)[0] in sent and text_of(2)[-1] in sent
    assert not any(p in sent for n in range(3, len(library.parts_of(STORY)) + 1) for p in text_of(n) if len(p) > 40)
    assert said["found"] and said["quote"] in sent and said["page_no"] == 1


async def test_a_tapped_paragraph_is_the_last_thing_jugnu_sees(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    page = library.parts_of(STORY)[1]["pages"][0]
    await ask(c, at, sitting=2, spot=[0, 1])
    sent = sarvam.doubts[0]["messages"][1]["content"]
    assert page[1] in sent and text_of(1)[0] in sent and f"stuck on:\n{page[1]}" in sent
    assert not any(p in sent for p in [*page[2:], *library.parts_of(STORY)[1]["pages"][1]] if len(p) > 40)
    r = await c.post(at, json={"question": "What is it?", "sitting": 2, "spot": [0, 999]})
    assert r.status_code == 404
    assert (await c.post(at, json={"question": "What is it?", "spot": [0, 1]})).status_code == 422


async def test_reading_an_early_part_again_hides_the_later_ones(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1, 2, 3, 4)
    await ask(c, at, sitting=2, spot=[0, 0])
    sent = sarvam.doubts[0]["messages"][1]["content"]
    assert not any(p in sent for n in (3, 4) for p in text_of(n) if len(p) > 40)


async def test_an_open_part_counts_only_once_finished(sarvam, new_client):
    c = await new_client()
    at = await open_story(c)
    for where in ({}, {"sitting": 1}):
        r = await c.post(at, json={"question": "Who is she?", **where})
        assert (r.status_code, r.json()["error"]["code"]) == (409, "no_pages_yet")
    assert sarvam.doubts == []


async def test_earlier_parts_are_searched_and_remembered(sarvam, new_client, query):
    await query("DELETE FROM part_vectors WHERE slug = %s", (STORY,))
    c = await new_client()
    at = await open_story(c, 1, 2, 3, 4, 5)
    far = max(text_of(1), key=len)
    await ask(c, at, f"What is this about: {far[:300]}")
    pages = sarvam.doubts[0]["messages"][1]["content"].split("Their question:")[0]
    assert far in pages and all(p in pages for n in (4, 5) for p in text_of(n))
    assert not all(p in pages for n in (1, 2, 3) for p in text_of(n))  # only the closest passages of the parts before
    texts = sum(len(b["input"]) for b in sarvam.embedded)
    await ask(c, at, "And this one?")
    assert sum(len(b["input"]) for b in sarvam.embedded) == texts + 1  # just the new question
    assert {r["n"] for r in await query("SELECT n FROM part_vectors WHERE slug = %s", (STORY,))} == {1, 2, 3}


# The locks


@pytest.mark.parametrize(("question", "lang"), [("Does she die in the end?", "en-IN"), ("आखिर में क्या होता है?", "hi-IN"), ("শেষে কী হয়?", "bn-IN")])
async def test_what_comes_later_never_reaches_the_writer(sarvam, new_client, question, lang):
    sarvam.doubt_kinds = {question[:6]: "ahead"}
    c = await new_client()
    said = await ask(c, await open_story(c, 1), question)
    assert sarvam.doubts == [] and not said["found"] and said["quote"] is None
    assert said["answer"] == jugnu._FIXED["ahead"][lang]


async def test_a_small_chance_of_asking_ahead_is_enough(sarvam, new_client):
    sarvam.probability = 0.4  # 0.4 for a word, 0.1 for each of the others
    c = await new_client()
    at = await open_story(c, 1)
    assert (await ask(c, at))["found"]
    sarvam.doubt_kinds, sarvam.probability = {"Does": "ahead"}, 0.31
    assert not (await ask(c, at, "Does it matter?"))["found"]


@pytest.mark.parametrize(("reply", "why"), [
    ({"found": True, "quote": "words that are on no page of this book at all", "answer": "A guess."}, "missing"),
    ({"found": False, "quote": "", "answer": ""}, "missing"),
    ("not json", "unsure"),
    ({"found": True, "quote": None, "answer": "It stays a mystery for now."}, "unsure"),
    ({"found": True, "quote": None, "answer": "You will find out soon."}, "unsure"),
    ({"found": True, "quote": None, "answer": "इसका जवाब अभी तक नहीं मिला है।"}, "unsure"),
])
async def test_an_answer_that_fails_a_lock_is_never_shown(sarvam, new_client, reply, why):
    if isinstance(reply, dict) and reply["quote"] is None:
        reply["quote"] = " ".join(text_of(1)[0].split()[:8])
    sarvam.doubt = reply
    c = await new_client()
    said = await ask(c, await open_story(c, 1))
    assert not said["found"] and said["answer"] == jugnu._FIXED[why]["en-IN"]
    assert len(sarvam.doubts) == (1 if reply == {"found": False, "quote": "", "answer": ""} else 2)


async def test_someone_from_a_later_page_is_never_named(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    later = next(n for k in range(2, 9) for p in text_of(k) for n in sorted(names_in(p)) if unknown_names(f"He is {n}.", text_of(1)) and n.lower() not in " ".join(sum((text_of(i) for i in range(1, 9)), [])))
    sarvam.doubt = {"found": True, "quote": " ".join(text_of(1)[0].split()[:8]), "answer": f"The man is afraid of {later}."}
    said = await ask(c, at)
    assert not said["found"] and later not in said["answer"]
    sarvam.doubt["answer"] = "It is like something Shakespeare would write."  # a name from outside the book is fine
    assert (await ask(c, at))["found"]


async def test_prism_has_the_last_word_and_no_answer_goes_out_without_it(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    sarvam.nouls["pages_read"] = 0.7
    assert (await ask(c, at))["answer"] == jugnu._FIXED["unsure"]["en-IN"]
    sarvam.nouls["pages_read"] = lambda body: 1 / 0
    with pytest.raises(ZeroDivisionError):
        await c.post(at, json={"question": "What is this?"})
    assert not [d for d in (await c.get(at)).json()["doubts"]]


@pytest.mark.parametrize(("question", "speaks", "rule"), [
    ("Why is she afraid?", "ta-IN", "English for English"), ("Wo itni dari hui kyun hai?", "hi-IN", "Hinglish for Hinglish"), ("वह डरी हुई क्यों है?", "en-IN", "Answer in Hindi,"),
    ("ती का घाबरली आहे?", "mr-IN", "Answer in Marathi,"), ("What does “trembling” mean here?", "ta-IN", "Answer in Tamil,"), ("What does “trembling” mean here?", "en-IN", "Answer in English,"),
    ("Tell me in Bengali why she is afraid", "en-IN", "If they ask for a language"), ("Why is the English officer angry?", "en-IN", "the language of their question")])
def test_jugnu_is_told_which_language_to_answer_in(question, speaks, rule):
    assert rule in jugnu._messages(jugnu.Doubt(question, ((1, "A page."),), language=speaks), "deeper", 0)[0]["content"]


async def test_an_answer_in_another_script_is_asked_for_again(sarvam, new_client):
    c = await new_client()
    at, quote = await open_story(c, 1), " ".join(text_of(1)[0].split()[:8])
    replies = [{"found": True, "quote": quote, "answer": "वह बहुत डरी हुई है।"}, {"found": True, "quote": quote, "answer": "She is very frightened."}]
    sarvam.doubt = lambda body: replies[len(sarvam.doubts) - 1]
    assert (await ask(c, at, "Why is she shaking?"))["answer"] == "She is very frightened."
    replies[1] = {"found": True, "quote": "words that are on no page of this book at all", "answer": "She is cold."}
    sarvam.doubts.clear()
    assert (await ask(c, at, "Why is she shaking?"))["answer"] == "वह बहुत डरी हुई है।"  # better than no answer


def test_two_lines_run_together_are_proof_by_the_one_that_is_there():
    doubt = jugnu.Doubt("Why?", ((3, "He pushed me and ran away? Bhulo went on crying. The master said, really?"),))
    assert jugnu._on_the_pages("He pushed me and ran away? Really?", doubt) == (3, "He pushed me and ran away")
    assert jugnu._on_the_pages("He killed the old captain. Really? Yes.", doubt) is None


def test_fixed_replies_speak_every_language_and_hint_at_nothing():
    for replies in jugnu._FIXED.values():
        assert len(replies) == 11
        for lang, text in replies.items():
            assert spoken_language(text, lang) == lang, (lang, text)
            assert not jugnu._HINT.search(text), text


# The reader's own book


async def add(c, at, *page_nos, first=0):
    return await c.post(f"{at}/pages", files=[("files", (f"{n}.jpg", photo(first + i), "image/jpeg")) for i, n in enumerate(page_nos)], data={"page_nos": [str(n) for n in page_nos]})


async def test_own_pages_are_read_asked_about_and_start_no_check(sarvam, new_client, query):
    c = await new_client()
    book = (await c.post("/books", json={"title": "A secret title"})).json()
    at = f"/books/{book['id']}/doubts"
    assert (await c.get(at)).json()["pages"] == []
    assert (await c.post(at, json={"question": "What is this?"})).json()["error"]["code"] == "no_pages_yet"
    sarvam.running_polls = 1
    r = await add(c, at, 41, 42)
    assert r.status_code == 202 and r.json()["reading"] == 2, r.text
    room = (await c.get(at)).json()
    assert (room["pages"], room["reading"]) == ([41, 42], 0)
    said = await ask(c, at, "What does harbour mean?")
    assert said["page_no"] == 41 and "secret title" not in json.dumps(sarvam.doubts)
    assert (await c.get("/today")).json()["streak"]["pages_today"] == 0 and await query("SELECT 1 FROM reading_sessions WHERE book_id = %s", (book["id"],)) == []
    # The same photo again costs nothing, even in another book.
    other = (await c.post("/books", json={"title": "Another"})).json()
    r = await add(c, f"/books/{other['id']}/doubts", 7)
    assert r.json()["pages"] == [7] and sarvam.parse_calls == 1


async def test_a_page_that_cannot_be_read_says_so(sarvam, new_client):
    c = await new_client()
    at = f"/books/{(await c.post('/books', json={'title': 'B'})).json()['id']}/doubts"
    sarvam.failing_jobs = 1
    room = (await add(c, at, 5)).json()
    assert (room["pages"], room["reading"], room["unreadable"]) == ([], 0, [5])
    assert (await add(c, at, 5)).json()["pages"] == [5]  # taken again
    assert (await add(c, at, 5, 5)).status_code == 422 and (await add(c, at, *range(1, 8))).status_code == 422
    assert (await add(c, await open_story(c), 1)).json()["error"]["code"] == "pages_not_needed"


async def test_page_text_is_gone_after_a_day(sarvam, new_client, query):
    c = await new_client()
    at = f"/books/{(await c.post('/books', json={'title': 'B'})).json()['id']}/doubts"
    await add(c, at, 5)
    await query("UPDATE doubt_pages SET purge_after = now() - INTERVAL '1 minute' WHERE user_id = %s", (c.user["id"],))
    assert (await c.get(at)).json()["pages"] == []
    await add(c, at, 6, first=9)
    assert [r["page_no"] for r in await query("SELECT page_no FROM doubt_pages WHERE user_id = %s", (c.user["id"],))] == [6]


async def test_a_visitor_can_ask_about_the_sample(sarvam, new_client):
    c = await new_client("demo")
    book = next(b for b in (await c.get("/books")).json() if b["title"] == "Meditations")
    at = f"/books/{book['id']}/doubts"
    assert (await c.get(at)).json()["pages"] == [12, 13]
    said = await ask(c, at, "Why does he expect rude people?")
    assert said["found"] and said["page_no"] == 12 and "Begin the morning" in sarvam.doubts[0]["messages"][1]["content"]


# Speaking, hearing, simpler, and keeping


async def test_a_spoken_doubt_an_answer_aloud_and_a_simpler_one(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    sarvam.heard = {WAV: "Holmes ने ऐसा क्यों कहा?"}
    r = await c.post(f"{at}/hear", files={"file": ("a.wav", WAV)}, data={"sitting": "1"})
    assert r.json() == {"text": "Holmes ने ऐसा क्यों कहा?"} and b"Holmes" in sarvam.dictated[0]
    first = await ask(c, at, r.json()["text"])
    assert (await c.get(f"/doubts/{first['id']}/audio")).headers["content-type"] == "audio/mpeg"
    sarvam.doubt = lambda body: {"found": True, "quote": first["quote"], "answer": "Like a dark room."}
    again = await c.post(f"/doubts/{first['id']}/simpler")
    assert again.status_code == 201 and again.json()["answer"] == "Like a dark room."
    assert first["answer"] in sarvam.doubts[-1]["messages"][1]["content"]
    assert [d["id"] for d in (await c.get(at)).json()["doubts"]] == [again.json()["id"], first["id"]]
    assert (await c.delete(f"/doubts/{first['id']}")).status_code == 204
    assert len((await c.get(at)).json()["doubts"]) == 1


async def test_simpler_sees_the_same_pages_and_no_more(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    first = await ask(c, at, sitting=1, spot=[0, 0])
    await open_story(c, 2, 3)
    await c.post(f"/doubts/{first['id']}/simpler")
    sent = sarvam.doubts[-1]["messages"][1]["content"]
    assert text_of(1)[0] in sent and not any(p in sent for n in (2, 3) for p in text_of(n) if len(p) > 40)


async def test_silence_and_an_empty_day(sarvam, new_client, env):
    c = await new_client()
    at = await open_story(c, 1)
    assert (await c.post(f"{at}/hear", files={"file": ("a.wav", WAV)})).json()["error"]["code"] == "no_speech"
    env(DAILY_USER_CAP_INR="0")
    r = await c.post(at, json={"question": "What is this?"})
    assert r.status_code == 402 and "Jugnu" in r.json()["error"]["message"]


async def test_doubts_belong_to_one_reader(sarvam, new_client):
    a, b = await new_client(), await new_client()
    at = await open_story(a, 1)
    doubt = await ask(a, at)
    for r in (await b.get(at), await b.post(at, json={"question": "What is this?"}), await add(b, at, 1), await b.post(f"{at}/hear", files={"file": ("a.wav", WAV)}),
              await b.get(f"/doubts/{doubt['id']}/audio"), await b.post(f"/doubts/{doubt['id']}/simpler"), await b.delete(f"/doubts/{doubt['id']}")):
        assert r.status_code == 404, r.text
    assert sarvam.parse_calls == 0


# Small parts


def test_passages_keep_every_word_and_their_page():
    pages = [["one two three"] * 100, ["short"]]
    cut = passages(pages, 11)
    assert " ".join(t for _, t in cut).split() == " ".join(p for page in pages for p in page).split()
    assert {n for n, _ in cut} == {11, 12} and max(len(t.split()) for _, t in cut) < 130


def test_names():
    assert names_in("Then he saw Mr. Darcy and Miss Bennet. She left. Jane-Anne stayed") == {"Darcy", "Bennet"}
    assert unknown_names("It means Darcy is proud.", ["DARCY walked in"]) == {"It"}
    assert unknown_names("Wickham scares him.", ["Darcy walked in"]) == {"Wickham"}
    assert unknown_names("यह डार्सी है", ["x"]) == set()


def test_vectors_survive_storage():
    from array import array
    a, b = array("f", [0.5] * 768), array("f", [0.25] * 768)
    assert embeddings.unpack(embeddings.pack([a, b])) == [a, b] and embeddings.likeness(a, b) == pytest.approx(1)
