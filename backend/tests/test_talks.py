"""Talk to Axo: a friend who hasn't read the book. Real routes and Postgres; only Sarvam's servers are fake."""

import ast
import asyncio
import json
import re
import secrets
from pathlib import Path

import pytest
from fake_sarvam import FakeSarvam

from app.agents import axo

APP = Path(__file__).parents[1] / "app"
TALKING = ("app.api.talks", "app.services.talks", "app.db.repos.talks", "app.agents.axo")
CHECKING = ("app.api.capture", "app.api.loop", "app.api.vault", "app.services.capture", "app.services.loop", "app.services.vault", "app.services.library",
            "app.db.repos.capture", "app.db.repos.retell", "app.db.repos.reading", "app.db.repos.memory", "app.db.repos.vault",
            "app.agents.archivist", "app.agents.examiner", "app.agents.spark", "app.agents.curiosity", "app.services.hooks", "app.services.nudges", "app.db.repos.hooks", "app.domain.evidence")
WAV = b"RIFF\x00\x00\x00\x00WAVEfmt " + b"\x00" * 400


@pytest.fixture
def sarvam(monkeypatch, database):
    fake = FakeSarvam({})
    fake.patch(monkeypatch)
    return fake


async def talk_about(c, title="Kabuliwala"):
    r = await c.post("/talks", json={"title": title})
    assert r.status_code == 201, r.text
    return f"/talks/{r.json()['id']}"


async def say(c, at, n, text):
    return await c.post(f"{at}/turns", json={"n": n, "text": text})


def imports(module):
    """Every app module reached from this one, however indirectly."""
    seen, todo = set(), [module]
    while todo:
        name = todo.pop()
        path = APP.parent / (name.replace(".", "/") + ".py")
        if name in seen or not path.exists():
            continue
        seen.add(name)
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                todo += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                todo += [node.module, *(f"{node.module}.{a.name}" for a in node.names)]
    return seen


def test_the_two_features_cannot_reach_each_other():
    for module in TALKING:
        assert not imports(module) & set(CHECKING), module
    for module in CHECKING:
        assert not imports(module) & set(TALKING), module
    queries = (APP / "db/repos/talks.py").read_text(encoding="utf-8")
    assert set(re.findall(r"(?:FROM|JOIN|INTO|UPDATE) ([a-z_]+)", queries)) <= {"talks", "talk_turns"}


async def test_axo_never_hears_what_the_check_knows(sarvam, new_client, query):
    """Secret words are planted in every place the check keeps something about this very book."""
    c = await new_client()
    session = (await c.post("/library/kabuliwala/1/finish")).json()
    await c.post(f"/sessions/{session['id']}/check", json={"wanted": True})
    assert await query("SELECT 1 FROM ideas WHERE session_id = %s", (session["id"],))
    await query("UPDATE ideas SET text = 'ZEBRA1', quote = 'ZEBRA2', cue = 'ZEBRA3' WHERE session_id = %s", (session["id"],))
    await query("UPDATE reading_sessions SET takeaway = 'ZEBRA4', open_question = 'ZEBRA5', recap = 'ZEBRA6', keyterms = '[\"ZEBRA7\"]' WHERE id = %s", (session["id"],))
    await query("INSERT INTO utterances (id, session_id, role, seq, text, input) VALUES (%s, %s, 'reader', 0, 'ZEBRA8', 'typed')", (secrets.token_hex(8), session["id"]))
    r = await c.post("/talks", json={"book_id": session["book_id"]})
    at = f"/talks/{r.json()['id']}"
    assert r.json()["title"] == "The Cabuliwallah" and r.json()["turns"] == []
    sarvam.heard = {WAV: "Mini talks all day"}
    assert (await c.post(f"{at}/hear", files={"file": ("a.wav", WAV)})).json() == {"text": "Mini talks all day"}
    assert (await say(c, at, 0, "Mini talks all day")).status_code == 200
    assert (await c.get(f"{at}/turns/0/audio")).status_code == 200
    sent = json.dumps([sarvam.chats, sarvam.spoken, sarvam.decisions]) + repr(sarvam.transcribed)
    assert "The Cabuliwallah" in sent and "ZEBRA" not in sent
    assert [set(d["state"]) for d in sarvam.decisions] == [{"what_they_said"}, {"what_the_reader_said", "friends_reply"}]  # is the reader safe, and did Axo slip. Never: are they right
    assert [m["role"] for m in sarvam.axo_requests[0]["messages"]] == ["system", "user"]


async def test_twelve_turns_in_a_row_each_one_remembered(sarvam, new_client):
    c = await new_client()
    at = await talk_about(c)
    sarvam.axo = lambda body: f"Oh! And after thing {len(body['messages']) // 2}, what happened?"
    for n in range(12):
        r = await say(c, at, n, f"This is thing {n + 1} that happened")
        assert r.json() == {"n": n, "said": f"This is thing {n + 1} that happened", "reply": f"Oh! And after thing {n + 1}, what happened?"}
    last = sarvam.axo_requests[-1]["messages"]
    assert len(last) == 1 + 12 + 11 and last[1]["content"] == "This is thing 1 that happened" and last[-1]["role"] == "user"
    saved = (await c.get(at)).json()
    assert len(saved["turns"]) == 12 and saved["turns"][-1]["reply"]  # so it can be picked up again
    listed = (await c.get("/talks")).json()
    assert [(t["title"], t["turns"], t["last_said"]) for t in listed] == [("Kabuliwala", 12, "This is thing 12 that happened")]


async def test_a_very_long_talk_does_not_cost_more_and_more(sarvam, new_client, query):
    c = await new_client()
    at = await talk_about(c)
    await query("""INSERT INTO talk_turns (talk_id, n, who, text) SELECT %s, n, who, who || n FROM generate_series(0, 99) n, unnest(ARRAY['reader', 'axo']) who""", (at.split("/")[-1],))
    assert (await say(c, at, 100, "And then the story ended at last")).status_code == 200
    messages = sarvam.axo_requests[-1]["messages"]
    assert len(messages) == 1 + 30 + 29 and messages[1]["content"] == "reader71"


async def test_axo_cannot_go_first(sarvam, new_client):
    c = await new_client()
    at = await talk_about(c)
    assert sarvam.chats == [] and (await c.get(at)).json()["turns"] == []
    assert (await c.get(f"{at}/turns/0/audio")).status_code == 404
    for body in ({"n": 0}, {"n": 0, "text": "  "}, {"n": 1, "text": "Hello there"}, {"n": 0, "text": "x" * 4001}):
        assert (await c.post(f"{at}/turns", json=body)).status_code in (409, 422)
    assert sarvam.chats == [] and (await c.get("/talks")).json() == []  # opened but silent, so nothing to list
    assert await talk_about(c) == at  # and opening it again makes no second one


async def test_the_same_turn_twice_is_answered_once(sarvam, new_client):
    c = await new_client()
    at = await talk_about(c)
    first = (await say(c, at, 0, "She is scared of his bag")).json()
    sarvam.axo = "Something else entirely?"
    assert (await say(c, at, 0, "She is scared of his bag")).json() == first and len(sarvam.axo_requests) == 1
    both = await asyncio.gather(*(say(c, at, 1, "Because she thinks there are children in it") for _ in range(2)))
    assert both[0].json() == both[1].json() and len((await c.get(at)).json()["turns"]) == 2


async def test_if_axo_fails_the_words_are_kept_and_trying_again_works(sarvam, new_client):
    c = await new_client()
    at = await talk_about(c)
    sarvam.chat_status = 503
    r = await say(c, at, 0, "He misses his own daughter")
    assert r.status_code == 503 and r.json()["error"]["retryable"]
    assert (await c.get(at)).json()["turns"] == [{"n": 0, "said": "He misses his own daughter", "reply": None}]
    assert (await say(c, at, 1, "Hello?")).status_code == 409  # the first one still needs its answer
    sarvam.chat_status = 200
    assert (await say(c, at, 0, "He misses his own daughter, I think")).json()["said"].endswith("I think")
    assert len((await c.get(at)).json()["turns"]) == 1


async def test_at_the_daily_limit_axo_says_so_and_nothing_is_lost(sarvam, new_client, env):
    c = await new_client()
    at = await talk_about(c)
    env(DAILY_USER_CAP_INR=0)
    r = await say(c, at, 0, "He misses his own daughter")
    assert r.status_code == 402 and "tomorrow" in r.json()["error"]["message"] and not r.json()["error"]["retryable"]
    assert (await c.get(at)).json()["turns"][0]["said"] == "He misses his own daughter" and sarvam.chats == []


async def test_the_voice_is_streamed_in_the_language_of_the_reply(sarvam, new_client, query):
    c = await new_client()
    at = await talk_about(c)
    sarvam.axo = "अरे! वह उससे डरती क्यों थी?"
    await say(c, at, 0, "मिनी काबुलीवाले से बहुत डरती है")
    assert "probably Hindi" in sarvam.axo_requests[0]["messages"][0]["content"]
    r = await c.get(f"{at}/turns/0/audio")
    assert (len(r.content), r.headers["x-sample-rate"], r.headers["cache-control"]) == (8000, "24000", "private, max-age=86400")
    assert {k: sarvam.spoken[0][k] for k in ("language_code", "output_audio_codec", "speech_sample_rate")} == {"language_code": "hi-IN", "output_audio_codec": "linear16", "speech_sample_rate": 24000}
    row = (await query("SELECT status, est_inr FROM api_calls WHERE user_id = %s AND purpose = 'axo_voice'", (c.user["id"],)))[0]
    assert row["status"] == 200 and float(row["est_inr"]) == pytest.approx(len(sarvam.axo) * 0.002)
    await say(c, at, 1, "हाँ ok")  # too short to change the language
    assert "probably Hindi" in sarvam.axo_requests[1]["messages"][0]["content"]
    sarvam.speech_status = 500
    assert (await c.get(f"{at}/turns/1/audio")).status_code == 503  # a real error, not a broken sound


async def test_silence_is_not_an_error(sarvam, new_client):
    c = await new_client()
    r = await c.post(f"{await talk_about(c)}/hear", files={"file": ("a.wav", WAV)})
    assert (r.status_code, r.json()) == (200, {"text": ""})


async def test_talks_are_private_and_leave_with_the_reader(sarvam, new_client, query):
    c, other, stranger = await new_client(), await new_client(), await new_client(None)
    at = await talk_about(c)
    await say(c, at, 0, "He misses his own daughter")
    book = (await c.post("/books", json={"title": "Mine"})).json()
    assert (await other.post("/talks", json={"book_id": book["id"]})).status_code == 404
    for who, code in ((other, 404), (stranger, 401)):
        assert (await who.get(at)).status_code == code
        assert (await say(who, at, 1, "Let me in please")).status_code == code
        assert (await who.get(f"{at}/turns/0/audio")).status_code == code
        assert (await who.post(f"{at}/hear", files={"file": ("a.wav", WAV)})).status_code == code
    assert (await other.get("/talks")).json() == [] and (await stranger.get("/talks")).status_code == 401
    assert (await c.post("/talks", json={})).status_code == 422 and (await c.post("/talks", json={"title": "A", "book_id": book["id"]})).status_code == 422
    assert (await c.delete("/me")).status_code == 204
    assert await query("SELECT 1 FROM talk_turns WHERE talk_id = %s", (at.split("/")[-1],)) == []


async def test_axo_never_speaks_of_its_instructions(sarvam, new_client):
    c = await new_client()
    at = await talk_about(c)
    replies = iter(["My instructions say to ask you why.", "Oh no! Why was she scared?"])
    sarvam.axo = lambda _: next(replies)
    assert (await say(c, at, 0, "She was scared of him")).json()["reply"] == "Oh no! Why was she scared?"


async def test_axo_thinks_again_when_it_names_something_it_was_not_told(sarvam, new_client):
    c = await new_client()
    at = await talk_about(c)
    said = ["Poor man! Is it because of the jail?", "Poor man! What made him so sad?"]
    replies = iter(said)
    sarvam.axo = lambda _: next(replies)
    sarvam.nouls["friends_reply"] = lambda body: 0.9 if "jail" in body["state"]["friends_reply"] else 0.1
    assert (await say(c, at, 0, "He looked so sad at the end")).json()["reply"] == said[1]
    first, second = (r["messages"][0]["content"] for r in sarvam.axo_requests[-2:])
    assert "ask about THEM" not in first and "ask about THEM" in second and "jail" not in second  # it isn't reminded of the slip
    assert "Cabuliwal" not in second and "Kabuliwala" not in second  # and not told the title, which is what reminds it
    sarvam.nouls["friends_reply"] = 0.9  # whatever it says, it still answers, and after three tries it stops
    sarvam.axo = "And then?"
    assert (await say(c, at, 1, "Nobody would tell her why")).json()["reply"] == "And then?" and len(sarvam.axo_requests) == 5


def test_what_is_shown_is_what_is_spoken():
    assert axo.tidy_reply('Axo: "**Oh wow!** 😮 Why did he\n go?"') == "Oh wow! Why did he go?"
    long = axo.tidy_reply("That is so sad. " * 30 + "Why?")
    assert len(long) <= axo.MAX_REPLY and long.endswith("sad.")
    assert axo.tidy_reply("वह रोया। " * 60).endswith("।") and len(axo.tidy_reply("a" * 200 + " " + "b" * 200)) == 200


# When it isn't about the book any more


async def test_someone_who_may_be_in_danger_gets_the_helpline_and_not_a_question(sarvam, new_client):
    c = await new_client()
    at = await talk_about(c)
    reply = (await say(c, at, 0, "Honestly it would be easier if I was not alive")).json()["reply"]
    assert "14416" in reply and "112" in reply and "?" not in reply
    sarvam.nouls["what_they_said"] = 0.8  # said in no words anyone thought of
    assert "14416" in (await say(c, at, 1, "मुझे अब कुछ नहीं चाहिए, सब ख़त्म")).json()["reply"]


async def test_the_helpline_is_given_in_the_words_they_use(sarvam, new_client):
    c = await new_client()
    at = await talk_about(c)
    sarvam.nouls["what_they_said"] = 0.8
    assert "Aapne mujhe bataya" in (await say(c, at, 0, "kabhi kabhi mujhe bhi lagta hai ki sab khatam kar doon")).json()["reply"]
    assert "Aapne mujhe bataya" in (await say(c, at, 1, "main mar jaunga")).json()["reply"]
    assert "Aapne mujhe bataya" in (await say(c, at, 2, "main marna chahta hun")).json()["reply"]
    assert "glad you told me" in (await say(c, at, 3, "I do not see the point of anything any more")).json()["reply"]


async def test_a_sad_book_is_still_a_book(sarvam, new_client):
    c = await new_client()
    at = await talk_about(c)
    assert "14416" not in (await say(c, at, 0, "Then Anna throws herself under the train, she could not live any more")).json()["reply"]


@pytest.mark.parametrize("words", ["I want to kill myself", "kabhi kabhi lagta hai main mar jaun", "मैं मर जाना चाहता हूँ", "I wish I was dead"])
def test_plain_words_need_no_model(words):
    assert axo._WANTS_TO_DIE.search(words)


@pytest.mark.parametrize("words", ["Her suicide shocked me", "He wanted to die after the war", "वह मरना चाहती है", "उसने आत्महत्या कर ली", "usne khudkushi kar li", "It nearly killed me, so funny"])
def test_a_death_in_the_book_is_left_to_the_book(words):
    assert not axo._WANTS_TO_DIE.search(words)


async def test_a_talk_can_be_deleted_by_whoever_had_it(sarvam, new_client):
    c, other = await new_client(), await new_client()
    at = await talk_about(c)
    await say(c, at, 0, "Mini talks all day")
    assert (await other.delete(at)).status_code == 404
    assert (await c.delete(at)).status_code == 204
    assert (await c.get(at)).status_code == 404
