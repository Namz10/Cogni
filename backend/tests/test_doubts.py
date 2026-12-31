"""Ask Lumen: answers from the pages that were read, and never a word about the rest. Real routes and Postgres; only Sarvam's servers are fake."""

import json
import re
import secrets
from pathlib import Path

import pytest
from fake_sarvam import FakeSarvam
from test_capture import photo
from test_talks import CHECKING, TALKING, WAV, imports

from app.agents import lumen
from app.domain.passages import about, lines_with, names_in, passages, unknown_names
from app.domain.text import spoken_language
from app.sarvam import embeddings
from app.services import doubts, library

APP = Path(__file__).parents[1] / "app"
STORY = "speckled-band"
NOT_HERE, OFF_TOPIC = ({"asks": "", "status": status, "quote": "", "answer": ""} for status in ("not_on_these_pages", "not_about_the_book"))


def says(answer, quote=None):
    return {"asks": "", "status": "answer", "quote": " ".join(text_of(1)[0].split()[:8]) if quote is None else quote, "answer": answer}


@pytest.fixture
def sarvam(monkeypatch, database):
    fake = FakeSarvam({1: "The lamp in the harbour went out before the captain came home that night.", 2: "Nobody asked him why, and he never said a word about it."})
    fake.patch(monkeypatch)
    return fake


async def open_story(c, *done, slug=STORY):
    book = (await c.post("/library/open", json={"ref": slug})).json()
    for n in done:
        assert (await c.post(f"/library/{slug}/{n}/finish")).status_code == 201
    return f"/books/{book['id']}/doubts"


async def ask(c, at, question="What does this mean?", **where):
    r = await c.post(at, json={"question": question, **where})
    assert r.status_code == 201, r.text
    return r.json()


def text_of(n, slug=STORY):
    return [p for page in library.parts_of(slug)[n - 1]["pages"] for p in page]


# The wall


def test_lumen_reaches_neither_axo_nor_what_the_check_found():
    assert not imports("app.agents.lumen") & (set(CHECKING) | set(TALKING))
    for module in TALKING:
        assert not imports(module) & {"app.services.doubts", "app.agents.lumen", "app.db.repos.doubts", "app.api.doubts"}
    queries = (APP / "db/repos/doubts.py").read_text(encoding="utf-8")
    tables = set(re.findall(r"(?:FROM|JOIN|INTO|UPDATE) ([a-z_]+)", queries))
    assert tables <= {"doubts", "doubt_pages", "part_vectors", "work_parts", "page_assets", "reading_sessions", "unnest", "now"}
    assert not re.search(r"ideas|verdicts|utterances|takeaway|hooks", queries)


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


async def test_a_tapped_paragraph_is_the_last_thing_lumen_sees(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    page = library.parts_of(STORY)[1]["pages"][0]
    await ask(c, at, sitting=2, spot=[0, 1])
    sent = sarvam.doubts[0]["messages"][1]["content"]
    assert page[1] in sent and text_of(1)[0] in sent and f"they are in:\n{page[1]}" in sent
    assert not any(p in sent for p in [*page[2:], *library.parts_of(STORY)[1]["pages"][1]] if len(p) > 40)
    r = await c.post(at, json={"question": "What is it?", "sitting": 2, "spot": [0, 999]})
    assert r.status_code == 404
    assert (await c.post(at, json={"question": "What is it?", "spot": [0, 1]})).status_code == 422


async def test_reading_an_early_part_again_uses_everything_read_and_nothing_else(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1, 2, 3)
    await ask(c, at, sitting=2, spot=[0, 0])
    sent = sarvam.doubts[0]["messages"][1]["content"]
    assert all(p in sent for n in (1, 2, 3) for p in text_of(n))  # read in any sitting, on any day
    assert not any(p in sent for n in range(4, len(library.parts_of(STORY)) + 1) for p in text_of(n) if len(p) > 40)
    assert sent.index(text_of(3)[-1]) < sent.rindex(text_of(2)[-1]) < sent.index("they are in:")  # what is in front of them comes last


async def test_an_open_part_counts_only_once_finished(sarvam, new_client):
    c = await new_client()
    at = await open_story(c)
    for where in ({}, {"sitting": 1}):
        r = await c.post(at, json={"question": "Who is she?", **where})
        assert (r.status_code, r.json()["error"]["code"]) == (409, "no_pages_yet")
    assert sarvam.doubts == []


async def test_earlier_parts_are_searched_and_remembered(sarvam, new_client, query, monkeypatch):
    monkeypatch.setattr(doubts, "ALL_WORDS", 0)  # as in a long book
    monkeypatch.setattr(doubts, "NEAREST", 1)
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
    assert said["answer"] == lumen._FIXED["ahead"][lang]


async def test_a_question_about_later_that_the_pages_already_answer_is_answered(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    sarvam.doubt_kinds, sarvam.could_answer = {"Do they": "ahead"}, 0.9
    assert (await ask(c, at, "Do they believe her?"))["found"]
    sarvam.judged = {**sarvam.judged, "later": 0.9, "secret": 0.9}  # and it is judged like any other
    assert not (await ask(c, at, "Do they believe her?"))["found"]


async def test_a_question_that_may_be_about_later_is_settled_by_the_pages(sarvam, new_client):
    """Under the bar the gate lets it through. The answer still has to pass, and a refusal still gives nothing away."""
    c = await new_client()
    at = await open_story(c, 1)
    sarvam.doubt_kinds, sarvam.probability = {"Does": "ahead"}, lumen.AHEAD - 0.01
    assert (await ask(c, at, "Does it matter?"))["found"]
    sarvam.doubt = NOT_HERE
    assert (await ask(c, at, "Does it matter?"))["answer"] == lumen._FIXED["missing"]["en-IN"]
    sarvam.probability = lumen.AHEAD
    sarvam.doubts.clear()
    assert (await ask(c, at, "Does it matter?"))["answer"] == lumen._FIXED["ahead"]["en-IN"] and sarvam.doubts == []


# What they picked


async def test_the_words_they_picked_are_what_lumen_explains(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    page = library.parts_of(STORY)[1]["pages"][0]
    words = " ".join(page[1].split()[:6])
    said = await ask(c, at, sitting=2, spot=[0, 1], words=words)
    sent = sarvam.doubts[-1]["messages"][1]["content"]
    assert f"words they picked:\n{words}" in sent and f"they are in:\n{page[1]}" in sent and said["words"] == words
    await c.post(f"/doubts/{said['id']}/simpler")
    assert f"words they picked:\n{words}" in sarvam.doubts[-1]["messages"][1]["content"]
    # The locks trust these words, so they can't be from a page that wasn't read.
    for wrong in (" ".join(text_of(5)[0].split()[:6]), " ".join(page[2].split()[:6])):
        r = await c.post(at, json={"question": "What does this mean?", "sitting": 2, "spot": [0, 1], "words": wrong})
        assert (r.status_code, r.json()["error"]["code"]) == (422, "words_not_there")
    assert (await c.post(at, json={"question": "What does this mean?", "words": words})).status_code == 422


async def test_the_buttons_need_no_guess_about_what_was_asked(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    page = library.parts_of(STORY)[1]["pages"][0]
    for question in (lumen.MEANS, lumen.SIMPLY, lumen.WHO):
        before = len(sarvam.decisions)
        assert (await ask(c, at, question, sitting=2, spot=[0, 1]))["found"]
        assert not [d for d in sarvam.decisions[before:] if "k" in d["questions"]]
    await ask(c, at, "explain me this", sitting=2, spot=[0, 1])
    assert next(d for d in sarvam.decisions[::-1] if "k" in d["questions"])["state"]["what_they_point_at"] == page[1]


async def test_every_draft_is_judged_with_the_question_and_what_was_picked(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    page = library.parts_of(STORY)[1]["pages"][0]
    await ask(c, at, "What is the green light?", sitting=2, spot=[0, 1])
    seen = next(d for d in sarvam.decisions if "responds" in d["questions"])["state"]
    assert (seen["question"], seen["what_they_point_at"], seen["answer"]) == ("What is the green light?", page[1], "It means they are afraid.")


async def test_saying_only_that_they_are_lost_is_asking_what_it_means(sarvam, new_client):
    """"Wait what" is no question to hold an answer against. The writer still gets their own words."""
    c = await new_client()
    at = await open_story(c, 1)
    for question, judged in (("explain me this", lumen.MEANS), ("What is the green light?", "What is the green light?")):
        await ask(c, at, question, sitting=2, spot=[0, 1])
        assert [d for d in sarvam.decisions if "responds" in d["questions"]][-1]["state"]["question"] == judged
        assert f"Their question: {question}" in sarvam.doubts[-1]["messages"][1]["content"]


async def test_hinglish_gets_hinglish(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    sarvam.doubt = lambda body: says("She is afraid." if len(sarvam.doubts) == 1 else "Woh dari hui hai.")
    sarvam.same_language = lambda body: 0.1 if body["state"]["answer"] == "She is afraid." else 0.9
    assert (await ask(c, at, "Woh itni dari hui kyun hai?"))["answer"] == "Woh dari hui hai."
    assert "answer in Hinglish" in sarvam.doubts[0]["messages"][0]["content"] and "answer in Hinglish" in sarvam.doubts[1]["messages"][3]["content"]


@pytest.mark.parametrize("failed, why, told", [
    ({"responds": 0.1}, "missing", "did not answer what they asked"), ({"secret": 0.9, "later": 0.3, "solve": 0.4}, "unsure", "said more about the story"),
    ({"denies": 0.6}, "missing", "these pages leave that open"), ({"more": 0.9, "tease": 0.8}, "unsure", "something will turn out or matter later")])
async def test_a_draft_that_fails_goes_back_with_the_reason(sarvam, new_client, failed, why, told):
    c = await new_client()
    at = await open_story(c, 1)
    fine = sarvam.judged
    sarvam.doubt = lambda body: says(f"Draft number {len(sarvam.doubts)}.")
    sarvam.judged = lambda body: fine if body["state"]["answer"] == "Draft number 2." else {**fine, **failed}
    assert (await ask(c, at))["answer"] == "Draft number 2."
    first, second = (d["messages"] for d in sarvam.doubts)
    assert second[:2] == first and "Draft number 1." in second[2]["content"] and told in second[3]["content"]
    # Never put right, it is never shown.
    sarvam.judged, before = {**fine, **failed}, len(sarvam.doubts)
    said = await ask(c, at)
    assert not said["found"] and said["answer"] == lumen._FIXED[why]["en-IN"] and len(sarvam.doubts) == before + lumen.ATTEMPTS


async def test_one_way_of_seeing_a_hint_is_not_enough(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    for one in ("more", "tease"):  # each alone is sometimes sure about an honest "these pages don't settle it"
        sarvam.judged[one], other = 0.9, sarvam.judged
        assert (await ask(c, at))["found"]
        sarvam.judged = {**other, one: 0.05}


async def test_before_saying_the_pages_dont_say_it_looks_further(sarvam, new_client, monkeypatch):
    monkeypatch.setattr(doubts, "ALL_WORDS", 0)
    monkeypatch.setattr(doubts, "NEAREST", 1)
    c = await new_client()
    at = await open_story(c, 1, 2, 3, 4)
    sarvam.doubt, sarvam.doubt_kinds = NOT_HERE, {"Who": "recall"}
    assert (await ask(c, at, "Who is the captain?"))["answer"] == lumen._FIXED["missing"]["en-IN"]
    first, second = (d["messages"][1]["content"] for d in sarvam.doubts)
    assert len(second) > len(first) and all(p in second for n in (1, 2, 3, 4) for p in text_of(n))


async def test_a_question_far_into_a_book_finds_the_beginning(sarvam, new_client, monkeypatch):
    """The paragraph on the screen must not lead the search away from what was asked, and a name brings the pages that name is on."""
    monkeypatch.setattr(doubts, "ALL_WORDS", 0)
    monkeypatch.setattr(doubts, "NEAREST", 2)
    c = await new_client()
    at = await open_story(c, *range(1, 9))
    sarvam.embedded.clear()
    await ask(c, at, "Who is Roylott?", sitting=9, spot=[0, 0])
    wanted = next(b["input"] for b in sarvam.embedded if len(b["input"]) == 2)
    assert wanted[0].endswith("Who is Roylott?") and text_of(9)[0][:40] in wanted[1]
    first = next(p for n in range(1, 8) for p in text_of(n) if "Roylott" in p)
    assert first in sarvam.doubts[-1]["messages"][1]["content"]


async def test_a_word_is_explained_even_if_the_pages_dont(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    sarvam.doubt_kinds, sarvam.doubt = {"manor": "word"}, lambda body: NOT_HERE if len(sarvam.doubts) == 1 else says("A big house in the country.", "")
    assert (await ask(c, at, "What does manor-house mean?"))["answer"] == "A big house in the country."
    sarvam.doubt = NOT_HERE
    assert not (await ask(c, at, "What does manor-house mean?"))["found"]  # asked twice, it stays no


async def test_a_refusal_has_to_be_true_too(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    sarvam.doubt_kinds = {"": "recall"}
    sarvam.doubt, sarvam.could_answer = lambda body: NOT_HERE if len(sarvam.doubts) == 1 else says("He is a detective."), 0.9
    assert (await ask(c, at, "jasoos kaun hai?"))["answer"] == "He is a detective."
    assert "do say something that answers it" in sarvam.doubts[1]["messages"][3]["content"]
    sarvam.doubt = NOT_HERE
    sarvam.doubts.clear()
    assert not (await ask(c, at, "Which one is Holmes?"))["found"] and len(sarvam.doubts) == 2  # asked twice, it stays no
    sarvam.could_answer = 0.1
    for refusal, why in ((NOT_HERE, "missing"), (OFF_TOPIC, "other")):
        sarvam.doubts.clear()
        sarvam.doubt = refusal
        assert (await ask(c, at, "Which one is Gandalf?"))["answer"] == lumen._FIXED[why]["en-IN"] and len(sarvam.doubts) == 1  # these are true


def test_an_answer_is_judged_by_the_passages_it_is_about():
    pages = [(n, f"The road went on past field {n} and the day was long.") for n in range(1, 400)]
    pages[7] = (8, "Mary read great books and made extracts.")
    found = about("Mary is the one who reads great books and makes extracts.", pages, 200)
    pages[90] = (91, "Lydia went to Brighton with the regiment.")
    both = about("Mary read great books and made extracts, and Lydia went to Brighton.", [*pages, *((n, "Mary read great books.") for n in range(400, 420))], 40)
    assert {8, 91} <= {n for n, _ in both}  # not forty words about Mary
    assert (8, "Mary read great books and made extracts.") in found and found == sorted(found) and len(found) < 30
    doubt = lumen.Doubt("Which one is Mary?", pages)
    assert "Mary read great books" in lumen._evidence("Mary reads great books.", doubt) and len(lumen._evidence("Mary reads.", doubt).split()) < lumen.EVIDENCE_WORDS + 200
    assert len(lumen._evidence("मैरी किताबें पढ़ती है।", doubt).split()) > 4_000  # in another script no word matches, so Prism sees it all


async def test_an_ordinary_word_with_a_capital_is_nobody(sarvam, new_client):
    """The bug that made Lumen refuse "What does this mean?" on the first page of Meditations: "Since" is printed once in that book, on a later page.
    A capital can't tell. The lines it is in can."""
    c = await new_client()
    at = await open_story(c, slug="meditations-2")
    line = library.parts_of("meditations-2")[0]["pages"][0][0]
    sarvam.doubt, sarvam.in_story = says("Some people will be rude today. Since they are your family too, don't be angry.", " ".join(line.split()[:8])), 0.03
    assert (await ask(c, at, sitting=1, spot=[0, 0]))["found"] and len(sarvam.doubts) == 1
    shown = next(d for d in sarvam.decisions if "lines_0" in d["state"])
    assert "Since" in shown["questions"]["q0"]["instructions"] and all("Since" in line for line in shown["state"]["lines_0"])


def test_the_lines_that_say_most_about_a_word_come_first():
    text = "Rose was late. He gave her a rose. Then Rose laughed.\nWe saw Rose."
    assert lines_with("Rose", text) == ["Then Rose laughed.", "We saw Rose.", "Rose was late."] and lines_with("Ros", text) == []


@pytest.mark.parametrize(("reply", "why"), [
    ({"status": "answer", "quote": "words that are on no page of this book at all", "answer": "A guess."}, "missing"),
    ("not json", "unsure"), ({"status": "answer", "quote": "", "answer": ""}, "unsure"), ({"status": "perhaps", "quote": "", "answer": "He did it."}, "unsure")])
async def test_an_answer_that_fails_a_lock_is_never_shown(sarvam, new_client, reply, why):
    sarvam.doubt, sarvam.doubt_kinds = reply, {"What": "deeper"}
    c = await new_client()
    said = await ask(c, await open_story(c, 1))
    assert not said["found"] and said["answer"] == lumen._FIXED[why]["en-IN"] and len(sarvam.doubts) == lumen.ATTEMPTS


async def test_someone_from_a_later_page_is_never_named(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    later = next(n for k in range(2, 9) for p in text_of(k) for n in sorted(names_in(p)) if unknown_names(f"He is {n}.", text_of(1)))
    sarvam.doubt = says(f"The man is afraid of {later}.")
    said = await ask(c, at)
    assert not said["found"] and later not in said["answer"]
    assert f"don't mention {later}" in sarvam.doubts[1]["messages"][3]["content"]
    # The writer is never told what the later lines say.
    lines = next(d for d in sarvam.decisions if "lines_0" in d["state"])["state"]["lines_0"]
    assert lines and not any(line in json.dumps(sarvam.doubts, ensure_ascii=False) for line in lines)
    before = len(sarvam.decisions)
    sarvam.doubt = says("It is like something Shakespeare would write.")  # nowhere in the book: general knowledge
    assert (await ask(c, at))["found"] and not [d for d in sarvam.decisions[before:] if "lines_0" in d["state"]]


async def test_prism_has_the_last_word_and_no_answer_goes_out_without_it(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    sarvam.judged = lambda body: 1 / 0
    with pytest.raises(ZeroDivisionError):
        await c.post(at, json={"question": "What is this?"})
    assert not [d for d in (await c.get(at)).json()["doubts"]]


@pytest.mark.parametrize(("question", "speaks", "rule"), [
    ("Why is she afraid?", "ta-IN", "English for English"), ("Wo itni dari hui kyun hai?", "hi-IN", "answer in Hinglish"), ("वह डरी हुई क्यों है?", "en-IN", "Answer in Hindi,"),
    ("ती का घाबरली आहे?", "mr-IN", "Answer in Marathi,"), ("What does “trembling” mean here?", "ta-IN", "Answer in Tamil,"), ("What does “trembling” mean here?", "en-IN", "Answer in English,"),
    ("Tell me in Bengali why she is afraid", "en-IN", "If they ask for a language"), ("Why is the English officer angry?", "en-IN", "the language of their question")])
def test_lumen_is_told_which_language_to_answer_in(question, speaks, rule):
    assert rule in lumen._messages(lumen.Doubt(question, ((1, "A page."),), language=speaks))[0]["content"]


async def test_an_answer_in_another_script_is_asked_for_again(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    replies = [says("वह बहुत डरी हुई है।"), says("She is very frightened."), says("She is cold.", "words that are on no page of this book at all")]
    sarvam.doubt = lambda body: replies[len(sarvam.doubts) - 1]
    assert (await ask(c, at, "Why is she shaking?"))["answer"] == "She is very frightened."
    replies[1] = replies[2]
    sarvam.doubts.clear()
    assert (await ask(c, at, "Why is she shaking?"))["answer"] == "वह बहुत डरी हुई है।"  # better than no answer


def test_two_lines_run_together_are_proof_by_the_one_that_is_there():
    doubt = lumen.Doubt("Why?", ((3, "He pushed me and ran away? Bhulo went on crying. The master said, really?"),))
    assert lumen._on_the_pages("He pushed me and ran away? Really?", doubt) == (3, "He pushed me and ran away")
    assert lumen._on_the_pages("He killed the old captain. Really? Yes.", doubt) is None
    long = lumen.Doubt("What happened to it?", ((3, "He spoke."), (4, "One of the candles was blown out, and the little machine suddenly swung round, became indistinct, was seen as a ghost for a second perhaps, as an eddy of faintly glittering brass and ivory; and it was gone—vanished!")))
    assert lumen._on_the_pages("the little machine suddenly swung round, became indistinct, was seen as a ghost for a second perhaps, and it was gone—vanished!", long) == (
        4, "the little machine suddenly swung round, became indistinct, was seen as a ghost for a second perhaps")
    assert lumen._on_the_pages("It was gone and he wept for it all night long.", long) is None


def test_fixed_replies_speak_every_language_and_hint_at_nothing():
    for replies in lumen._FIXED.values():
        assert len(replies) == 11
        for lang, text in replies.items():
            assert spoken_language(text, lang) == lang, (lang, text)
    assert lumen._FIXED_HINGLISH.keys() == lumen._FIXED.keys()


@pytest.mark.parametrize(("question", "starts"), [("Aage kya hoga? Kaun marega?", "Mere paas"), ("What happens next?", "I only know"), ("आगे क्या होगा?", "मेरे पास")])
def test_a_fixed_reply_is_in_the_language_of_the_question(question, starts):
    assert lumen.fixed("ahead", lumen.Doubt(question, "Dracula", ())).text.startswith(starts)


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


# Speaking, hearing, simpler, and keeping


async def test_a_spoken_doubt_an_answer_aloud_and_a_simpler_one(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    sarvam.heard = {WAV: "Holmes ने ऐसा क्यों कहा?"}
    r = await c.post(f"{at}/hear", files={"file": ("a.wav", WAV)}, data={"sitting": "1"})
    assert r.json() == {"text": "Holmes ने ऐसा क्यों कहा?"} and b"Holmes" in sarvam.dictated[0]
    first = await ask(c, at, r.json()["text"])
    assert (await c.get(f"/doubts/{first['id']}/audio")).headers["content-type"] == "audio/mpeg"
    sarvam.doubt = says("Like a dark room.", first["quote"])
    again = await c.post(f"/doubts/{first['id']}/simpler")
    assert again.status_code == 201 and again.json()["answer"] == "Like a dark room."
    assert first["answer"] in sarvam.doubts[-1]["messages"][1]["content"]
    assert [d["id"] for d in (await c.get(at)).json()["doubts"]] == [again.json()["id"], first["id"]]
    assert (await c.delete(f"/doubts/{first['id']}")).status_code == 204
    assert len((await c.get(at)).json()["doubts"]) == 1


async def test_simpler_sees_the_same_pages_and_no_more(sarvam, new_client):
    c = await new_client()
    at = await open_story(c, 1)
    first = await ask(c, at, sitting=2, spot=[0, 0])
    await c.post(f"/doubts/{first['id']}/simpler")
    sent = [d["messages"][1]["content"].split("You explained it like this")[0] for d in sarvam.doubts]
    assert text_of(1)[0] in sent[1] and sent[0].strip() == sent[1].strip()


async def test_silence_and_an_empty_day(sarvam, new_client, env):
    c = await new_client()
    at = await open_story(c, 1)
    assert (await c.post(f"{at}/hear", files={"file": ("a.wav", WAV)})).json()["error"]["code"] == "no_speech"
    env(DAILY_USER_CAP_INR="0")
    r = await c.post(at, json={"question": "What is this?"})
    assert r.status_code == 402 and "Lumen" in r.json()["error"]["message"]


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
    assert unknown_names("a Swede and the Darcys", ["Darcy hates them Swedes"]) == set()
    assert unknown_names("यह डार्सी है", ["x"]) == set()


def test_vectors_survive_storage():
    from array import array
    a, b = array("f", [0.5] * 768), array("f", [0.25] * 768)
    assert embeddings.unpack(embeddings.pack([a, b])) == [a, b] and embeddings.likeness(a, b) == pytest.approx(1)
