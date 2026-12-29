"""The question that brings a reader back: what it is written from, what may never be in it, when it is asked, and the notification."""

import base64
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fake_sarvam import FakeSarvam

from app.agents import curiosity
from app.clock import utcnow
from app.domain.nudges import awake, next_call, usual_time
from app.services import hooks, library, nudges, push

STORY = "speckled-band"
WHISTLE = "Why would anyone whistle in the middle of the night?"


@pytest.fixture
def sarvam(monkeypatch, database):
    fake = FakeSarvam({})
    fake.patch(monkeypatch)
    for part in library.parts_of(STORY):  # these tests are about the writer, which the books that come with Cogni don't need
        monkeypatch.delitem(part, "question", raising=False)
    return fake


def line(n, page=0, paragraph=0, take=9):
    return " ".join(library.parts_of(STORY)[n - 1]["pages"][page][paragraph].split()[:take])


def says(*questions, n=2):
    return json.dumps({"questions": [{"question": q, "quote": line(n, k % 2)} for k, q in enumerate(questions)]})


async def read(c, n, slug=STORY):
    r = await c.post(f"/library/{slug}/{n}/finish")
    assert r.status_code == 201, r.text
    return r.json()


async def home(c):
    return (await c.get("/today")).json()["hook"]


async def leave(c):
    assert (await c.post("/presence", json={"away": True})).status_code == 204


# Writing it


async def test_written_when_the_reader_leaves_from_what_they_did_and_what_comes_next(sarvam, new_client, query):
    c = await new_client()
    s = await read(c, 1)
    book = s["book_id"]
    await c.post(f"/books/{book}/doubts", json={"question": "Why is she shivering like that?"})
    talk = (await c.post("/talks", json={"book_id": book})).json()
    await c.post(f"/talks/{talk['id']}/turns", json={"n": 0, "text": "I think her stepfather is hiding things"})
    sarvam.chats.clear()
    sarvam.recap = says(WHISTLE, "Who would lock their door against their own family?")
    assert await home(c) is None
    await leave(c)
    sent, looked = (chat["messages"][1]["content"] for chat in sarvam.chats[-2:])
    assert "Why is she shivering like that?" in sent and "her stepfather is hiding things" in sent
    assert " ".join(library.parts_of(STORY)[0]["pages"][1][-1].split()[-8:]) in " ".join(sent.split())
    everything = json.dumps(sarvam.chats[-2]["messages"], ensure_ascii=False)
    assert line(2) not in everything and "Speckled" not in everything  # what writes the question can't give away what it never got
    assert line(2) in looked and line(3) not in looked  # the answer is looked for afterwards, one part ahead and no further
    assert c.user["handle"] not in sent
    calls = len(sarvam.chats)
    hook = await home(c)
    assert (hook["question"], hook["n"], hook["pop"], hook["after_page"]) == (WHISTLE, 0, True, 2) and "quote" not in hook
    await leave(c)
    assert len(sarvam.chats) == calls  # nothing new happened, so nothing is written or paid for
    await c.post(f"/talks/{talk['id']}/turns", json={"n": 1, "text": "And I really want to know what the whistle is"})
    sarvam.chats.clear()
    await leave(c)
    assert "what the whistle is" in sarvam.chats[0]["messages"][1]["content"]


async def test_a_question_that_fails_a_lock_is_never_asked(sarvam, new_client):
    c = await new_client()
    book = (await read(c, 1))["book_id"]
    sarvam.curious = {"snake": (0.95, 0.9, 0.9, 0.9), "breakfast": (0.05, 0.1, 0.9, 0.9), "hunted": (0.3, 0.9, 0.9, 0.9)}
    sarvam.recap = json.dumps({"questions": [
        {"question": "Did you know the doctor keeps a snake in his room?", "quote": line(2)},
        {"question": "What did they all have for breakfast that same morning?", "quote": line(2)},
        {"question": "Why does she look like a hunted animal in the early morning?", "quote": line(2)}]})  # not sure to be safe, and it has a word from the next pages
    hook = (await c.post(f"/books/{book}/hook")).json()
    assert hook is None and len(sarvam.chats) == 4  # two tries of two, then rather nothing than a question that gives something away


async def test_nobody_the_reader_has_not_met_is_named(sarvam, new_client):
    whole = "\n".join(p for part in library.parts_of(STORY) for page in part["pages"] for p in page)
    first = "\n".join(p for page in library.parts_of(STORY)[0]["pages"] for p in page)
    stranger = next(n for n in ("Roylott", "Percy", "Armitage", "Stoner", "Julia", "Stoke") if n in whole and n not in first)
    c = await new_client()
    book = (await read(c, 1))["book_id"]
    sarvam.recap = says(f"What does {stranger} want from her so badly?", WHISTLE)
    hook = (await c.post(f"/books/{book}/hook")).json()
    assert hook["question"] == WHISTLE


async def test_written_in_the_readers_language(sarvam, new_client):
    c = await new_client(speak_lang="hi-IN")
    book = (await read(c, 1))["book_id"]
    sarvam.recap = says(WHISTLE, "आधी रात को सीटी की आवाज़ कहाँ से आ रही थी?")
    assert (await c.post(f"/books/{book}/hook")).json()["question"].startswith("आधी रात")


async def test_works_with_sarvam_down_and_ends_with_the_book(sarvam, new_client, env):
    c = await new_client()
    book = (await read(c, 1))["book_id"]
    env(GLOBAL_DAILY_CAP_INR=0)
    assert (await c.post(f"/books/{book}/hook")).json() is None
    assert (await c.get("/today")).status_code == 200
    await read(c, len(library.parts_of(STORY)))
    assert (await c.post(f"/books/{book}/hook")).json() is None


async def test_a_paper_book_is_never_made_up(sarvam, new_client):
    c = await new_client()
    book = (await c.post("/books", json={"title": "Meditations"})).json()["id"]
    s = (await c.post("/sessions", json={"book_id": book, "page_from": 1, "page_to": 5})).json()
    assert (await c.post(f"/books/{book}/hook")).json() is None and sarvam.chats == []
    await c.post(f"/sessions/{s['id']}/seal", json={"open_question": "Why does he keep talking to himself?"})
    assert (await c.post(f"/books/{book}/hook")).json()["question"] == "Why does he keep talking to himself?"


async def test_a_line_that_is_not_on_the_page_is_never_shown_as_the_answer(sarvam, new_client):
    c = await new_client()
    book = (await read(c, 1))["book_id"]
    sarvam.recap = json.dumps({"questions": [{"question": WHISTLE, "quote": "a line that is nowhere on any of these pages at all"}]})
    assert (await c.post(f"/books/{book}/hook")).json()["question"] == WHISTLE
    await c.post(f"/books/{book}/hook/seen", json={"after_page": 2, "n": 0})
    s = await read(c, 2)
    assert (await c.get(f"/sessions/{s['id']}/after")).json()["answered"] == {"question": WHISTLE, "guess": None, "quote": None, "page_no": None, "still_open": False}


# Asking it


@pytest.mark.parametrize(("written", "asked"), [
    ("Why did Julia point at the room before she died, Helen?", "Why did Julia point at the room before she died?"),
    ("What did he do with the money, Dr. Roylott?", "What did he do with the money?"),
    ("डॉक्टर ने उन पैसों का क्या किया, क्या?", "डॉक्टर ने उन पैसों का क्या किया?"),
    ("Who was at the window that night, Helen or Julia?", "Who was at the window that night, Helen or Julia?"),
])
def test_a_question_is_put_to_the_reader_not_to_someone_in_the_book(written, asked):
    assert curiosity._TAIL.sub("?", written) == asked


def test_nobody_is_called_i_or_you():
    for q in ("Why did I compare John to a tyrant?", "Why did Tom sound so cold with you?", "उस औरत ने तुम्हें जाने से क्यों रोका?"):
        assert curiosity._SOMEONE.search(q)
    for q in ("Why did the young man hide the axe in his coat?", "What did Mini think was in the bag?", "हेलेन के बाल सफेद क्यों हो गए?"):
        assert not curiosity._SOMEONE.search(q)


def test_each_question_is_put_in_front_of_them_once():
    now = datetime(2026, 12, 29, 9, tzinfo=UTC)
    row = {"picks": [1, 2], "at": 0, "shown_at": None}
    assert hooks.turn(row, now) == (0, True)
    assert hooks.turn({**row, "shown_at": now - timedelta(hours=1)}, now) == (0, False)
    assert hooks.turn({**row, "shown_at": now - timedelta(hours=13)}, now) == (1, True)
    assert hooks.turn({**row, "at": 1, "shown_at": now - timedelta(days=3)}, now) == (1, False)


async def test_seen_guessed_and_answered_by_the_page(sarvam, new_client):
    c, other = await new_client(), await new_client()
    book = (await read(c, 1))["book_id"]
    sarvam.recap = says(WHISTLE)
    await c.post(f"/books/{book}/hook")
    seen = {"after_page": 2, "n": 0, "guess": "To call a dog"}
    assert (await other.post(f"/books/{book}/hook/seen", json=seen)).status_code == 404
    assert (await other.post(f"/books/{book}/hook")).status_code == 404
    assert (await c.post(f"/books/{book}/hook/seen", json=seen)).status_code == 204
    hook = await home(c)
    assert (hook["pop"], hook["guess"]) == (False, "To call a dog")
    s = await read(c, 2)
    answered = (await c.get(f"/sessions/{s['id']}/after")).json()["answered"]
    assert (answered["question"], answered["guess"], answered["page_no"]) == (WHISTLE, "To call a dog", 3) and line(2)[4:20] in answered["quote"]


# When to call


IST = "Asia/Kolkata"


def at(day, hour, minute=0):
    return datetime(2026, 12, day, hour, minute, tzinfo=UTC) - timedelta(hours=5, minutes=30)  # given in Indian time


def test_calls_come_an_hour_later_the_next_day_and_once_more():
    evenings = [at(26, 20), at(27, 20, 30), at(28, 19)]
    assert usual_time(evenings, IST).hour == 20
    first = next_call(0, at(28, 19), evenings, IST)
    assert first == at(28, 20)
    second = next_call(1, first, evenings, IST)
    assert second == at(29, 20)
    third = next_call(2, second, evenings, IST)
    assert third == at(31, 20)
    assert next_call(3, third, evenings, IST) is None
    assert next_call(0, at(28, 19) + timedelta(days=8), evenings, IST) is None


def test_never_at_night():
    assert next_call(0, at(28, 21, 30), [at(28, 21)], IST) == at(29, 8)
    assert awake(at(28, 3), IST) == at(28, 8) and awake(at(28, 8), IST) == at(28, 8) and awake(at(28, 21, 59), IST) == at(28, 21, 59)
    assert next_call(1, at(29, 8), [at(28, 23, 30)], IST) == at(30, 8)  # someone who reads at midnight is called in the morning


# The message


def test_the_message_is_locked_as_the_standard_says():
    """RFC 8291, appendix A."""
    def key(text):
        return ec.derive_private_key(int.from_bytes(push.unb64(text), "big"), ec.SECP256R1())
    body = push.encrypt(b"When I grow up, I want to be a watermelon", "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4",
                        "BTBZMqHH6r4Tts7J_aSIgg", salt=push.unb64("DGv6ra1nlYgDCS1FRnbzlw"), once=key("yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw"))
    assert push.b64(body) == ("DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN")


@pytest.fixture
def phones(monkeypatch):
    """Stands in for the browsers' push services."""
    class Phones:
        sent, status = [], 201

        def handle(self, request):
            self.sent.append(request)
            return httpx.Response(self.status)
    fake = Phones()
    fake.sent = []
    monkeypatch.setattr(push, "new_client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(fake.handle)))
    return fake


def device(host="fcm.googleapis.com", name="one"):
    key = ec.generate_private_key(ec.SECP256R1()).public_key()
    return {"endpoint": f"https://{host}/fcm/send/{name}", "p256dh": push.b64(push._point(key)), "auth": base64.urlsafe_b64encode(b"0" * 16).rstrip(b"=").decode()}


async def test_only_real_push_services_are_ever_called(new_client, phones):
    c = await new_client()
    for host in ("169.254.169.254", "localhost", "evil.example", "fcm.googleapis.com.evil.example", "fcm.googleapis.com:8443", "x@evil.example"):
        assert (await c.post("/push/devices", json=device(host))).status_code == 422, host
    assert (await c.post("/push/devices", json={**device(), "endpoint": "http://fcm.googleapis.com/x"})).status_code == 422
    assert (await c.post("/push/devices", json={**device(), "p256dh": "A" * 87})).status_code == 422
    assert phones.sent == []


async def test_a_device_is_kept_quietly(new_client, phones, query):
    c = await new_client()
    assert (await c.post("/push/devices", json=device())).status_code == 204
    assert phones.sent == [] and len(await query("SELECT 1 FROM push_devices WHERE user_id = %s", (c.user["id"],))) == 1


@pytest.fixture
def clock(monkeypatch):
    """The time where nudges are planned and sent. It is noon in India to begin with."""
    class Clock:
        now = (utcnow() + timedelta(days=1)).replace(hour=6, minute=30, second=0, microsecond=0)
    monkeypatch.setattr(nudges, "utcnow", lambda: Clock.now)
    monkeypatch.setattr(hooks, "utcnow", lambda: Clock.now)
    return Clock


async def test_the_call_comes_with_the_next_question_and_stops_when_they_are_back(sarvam, new_client, phones, clock, query, env):
    env(CRON_SECRET="a-secret-for-this-test")
    c = await new_client(tz=IST)

    async def tick(hours=0.0):
        clock.now += timedelta(hours=hours)
        r = await c.get("/nudges/run", headers={"Authorization": "Bearer a-secret-for-this-test"})
        return r.json()["called"]
    await c.post("/push/devices", json=device())
    s = await read(c, 1)
    await query("UPDATE reading_sessions SET created_at = %s WHERE id = %s", (clock.now, s["id"]))
    second, third = "Who would lock their door against their own family?", "How did a healthy young woman come to be so afraid?"
    sarvam.recap = says(WHISTLE, second, third)
    await leave(c)
    phones.sent.clear()
    assert await tick(0.9) == 0
    assert await tick(0.2) == 1 and len(phones.sent) == 1
    sent = phones.sent[0]
    claims = json.loads(push.unb64(sent.headers["Authorization"].split("t=")[1].split(".")[1]))
    assert claims["aud"] == "https://fcm.googleapis.com" and c.user["handle"] not in str(claims) and sent.headers["Content-Encoding"] == "aes128gcm"
    assert (await c.get("/push/key")).json()["key"] in sent.headers["Authorization"]
    assert (await home(c))["question"] == WHISTLE  # what the phone asked is what the app asks
    assert await tick() == 0  # never twice
    await c.post("/presence", json={"away": False})
    assert await tick(30) == 0 and len(phones.sent) == 1  # they came back, so the plan is gone
    await c.post(f"/books/{s['book_id']}/hook/seen", json={"after_page": 2, "n": 0})
    await leave(c)  # and left again without reading
    due = (await query("SELECT due_at FROM nudges WHERE user_id = %s", (c.user["id"],)))[0]["due_at"]
    clock.now = due
    assert await tick() == 1
    assert (await home(c))["question"] == second
    clock.now = (await query("SELECT due_at FROM nudges WHERE user_id = %s", (c.user["id"],)))[0]["due_at"]
    assert await tick() == 1
    assert (await query("SELECT due_at FROM nudges WHERE user_id = %s", (c.user["id"],)))[0]["due_at"] is None  # three, then silence


async def test_a_lost_phone_is_forgotten_and_a_paused_book_is_quiet(sarvam, new_client, phones, clock, query, env):
    env(CRON_SECRET="a-secret-for-this-test")
    run = {"headers": {"Authorization": "Bearer a-secret-for-this-test"}}
    c = await new_client(tz=IST)
    await c.post("/push/devices", json=device())
    s = await read(c, 1)
    await query("UPDATE reading_sessions SET created_at = %s WHERE id = %s", (clock.now, s["id"]))
    sarvam.recap = says(WHISTLE)
    await leave(c)
    await c.patch(f"/books/{s['book_id']}", json={"status": "paused"})
    clock.now += timedelta(hours=2)
    assert (await c.get("/nudges/run", **run)).json() == {"called": 0}
    await c.patch(f"/books/{s['book_id']}", json={"status": "reading"})
    await leave(c)
    phones.status = 410
    clock.now = (await query("SELECT due_at FROM nudges WHERE user_id = %s", (c.user["id"],)))[0]["due_at"]
    await c.get("/nudges/run", **run)
    assert await query("SELECT 1 FROM push_devices WHERE user_id = %s", (c.user["id"],)) == []


async def test_only_the_schedule_can_run_it(new_client, env):
    c = await new_client()
    for secret, sent in (("", "Bearer "), ("", ""), ("right-one-here", "Bearer wrong"), ("right-one-here", "right-one-here")):
        env(CRON_SECRET=secret)
        assert (await c.get("/nudges/run", headers={"Authorization": sent})).status_code == 401
