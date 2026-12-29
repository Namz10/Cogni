"""The whole loop on a running Cogni, as a visitor meets it: every Sarvam product, on real calls.

Usage: python scripts/e2e_live.py [address]. Default: the live site. Takes about a minute and a half and costs about Rs 4.
It uses a sample account, which deletes itself. It never creates a username or password.
"""

import base64
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.sarvam.tts import VOICES  # noqa: E402

BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://cogni-tau-six.vercel.app").rstrip("/")
sys.stdout.reconfigure(encoding="utf-8")
web = httpx.Client(base_url=BASE + "/api/v1", headers={"X-Cogni-Request": "1"}, timeout=90)
checks: list[tuple[str, bool, str]] = []


def check(name: str, ok: object, detail: object = "") -> None:
    checks.append((name, bool(ok), str(detail)))
    print("ok  " if ok else "FAIL", name, "|", str(detail)[:170], flush=True)


def call(method: str, path: str, **kw) -> dict:
    r = web.request(method, path, **kw)
    if r.status_code >= 400:
        raise SystemExit(f"FAIL {method} {path}: {r.status_code} {r.text[:300]}")
    return r.json() if r.content and "json" in r.headers.get("content-type", "") else {"bytes": r.content}


def until(session: str, steps: set[str], limit: float = 90) -> tuple[dict, float]:
    start = time.time()
    while time.time() - start < limit:
        s = call("GET", f"/sessions/{session}/status")
        if s["step"] in steps:
            return s, time.time() - start
        time.sleep(0.8)
    raise SystemExit(f"FAIL {session} still at {s['step']} after {limit:.0f} s")


health = call("GET", "/health")
check("health", health["db"] == "ok" and health["sarvam_key_configured"], health)
me = call("POST", "/auth/demo", json={"speak_lang": "hi-IN", "tz": "Asia/Kolkata"})  # Hindi, so ideas are translated too


DONE = {"done", "idle", "no_source", "no_verdicts"}


def sample() -> str:
    """Speech, verdicts, and done. Nobody asks anything."""
    sid = call("POST", "/library/speckled-band/1/finish")["id"]  # the part the sample recording is about (SAMPLE in frontend/src/lib/plan.ts)
    call("POST", f"/sessions/{sid}/check", json={"wanted": True})
    call("POST", f"/sessions/{sid}/audio?seq=0", files={"file": ("clip", (ROOT / "frontend/public/sample-retelling.mp3").read_bytes())})
    call("POST", f"/sessions/{sid}/retell", json={"chunks": 1})
    _, took = until(sid, {"no_verdicts", "done"})
    report = call("GET", f"/sessions/{sid}/report")
    labels = [i["label"] for i in report["items"]]
    check("Saaras wrote the speech down", report["transcript"], report["transcript"])
    check("Prism gave verdicts", labels, f"{took:.1f} s after the recording: {labels}")
    check("Every idea shows the book's own words", labels and all(i["quote"] for i in report["items"]))
    check("The check asked nothing", report["state"] == "sealing" and not report["questions"], report["state"])
    finish(sid)
    return sid


def finish(sid: str, open_question: str | None = None) -> dict:
    until(sid, DONE)
    sealed = call("POST", f"/sessions/{sid}/seal", json={"open_question": open_question})
    check("Sealed", sealed["state"] == "sealed")
    return sealed


def own_book() -> str:
    """The reader's own book, with a photo of a page: Document AI and the Archivist."""
    book = call("POST", "/books", json={"title": "Walden", "author": "Henry David Thoreau", "book_lang": "en-IN"})
    sid = call("POST", "/sessions", json={"book_id": book["id"], "page_from": 98, "page_to": 99})["id"]
    call("POST", f"/sessions/{sid}/pages", files=[("files", ("page1", (ROOT / "eval/pages/02_walden_en.jpg").read_bytes()))], data={"page_nos": "98"})
    status, took = until(sid, DONE - {"no_verdicts"})
    check("Document AI read a page, 105B found ideas", status["ideas_count"], f"{status['ideas_count']} ideas in {took:.1f} s, {status['rejected_count']} refused")
    return sid


def library() -> str:
    """Read inside Cogni, close the book, tell it, and go on to the next part."""
    shelf = call("GET", "/library")
    check("Library is on the shelf", len(shelf) == 4, [(b["title"], b["sittings"]) for b in shelf])
    text = call("GET", "/library/kabuliwala/1")
    check("A sitting opens", len(text["pages"]) == 2, f"{text['words']} words")
    sid = call("POST", "/library/kabuliwala/1/finish")["id"]
    call("POST", f"/sessions/{sid}/check", json={"wanted": True})
    call("POST", f"/sessions/{sid}/retell", json={"text": "Mini चुप रह ही नहीं सकती, और उसके papa को उसका चुप रहना अजीब लगता है। वो काबुलीवाले से डरती है क्योंकि उसे लगता है bag में बच्चे हैं।"})
    _, took = until(sid, {"done", "no_verdicts"})
    labels = [i["label"] for i in call("GET", f"/sessions/{sid}/report")["items"]]
    check("Library retelling checked", labels, f"{took:.1f} s: {labels}")
    return sid


SAID = {  # ten turns of one conversation, spoken by Bulbul
    "en-IN": ["So I'm reading this story about a little girl called Mini. She is five and she talks all day long.", "There is this man from Kabul who sells dried fruit, and she is scared of him.",
              "Because he carries a big bag, and she thinks there are children inside it.", "Yeah, then he gives her nuts and raisins, and they become friends.", "I think he misses his own daughter back home, honestly."],
    "hi-IN": ["Mini की माँ को यह दोस्ती बिल्कुल पसंद नहीं है, वो बहुत डरती है।", "मुझे लगता है कि वो थोड़ा ज़्यादा ही डरती है।", "फिर एक दिन उसको police पकड़ कर ले जाती है, क्योंकि उसने किसी को चाकू मार दिया।",
              "हाँ, और जब वो वापस आता है तब Mini की शादी हो रही होती है।", "मुझे तो अंत में रोना आ गया, सच में।"]}


def clips() -> list[bytes]:
    """The ten turns as sound, just as the app sends it. Made once, then kept in scratch/."""
    from _common import client

    folder = ROOT / "scratch" / "talk-clips"
    folder.mkdir(parents=True, exist_ok=True)
    for lang, lines in SAID.items():
        for n, text in enumerate(lines):
            file = folder / f"{lang}-{n}.wav"
            if not file.exists():
                made = client().text_to_speech.convert(text=text, language_code=lang, model="bulbul:v4-flash", speaker="dev_en_recovery" if lang == "en-IN" else VOICES[lang][1],
                                                       output_audio_codec="wav", speech_sample_rate=16_000)
                file.write_bytes(base64.b64decode("".join(made.audios)))
    return [(folder / f"{lang}-{n}.wav").read_bytes() for lang, lines in SAID.items() for n in range(len(lines))]


def talk(sounds: list[bytes]) -> list[tuple[float, float]]:
    """A conversation at the pace of the app: words go off 0.6 s after the last one, and the turn ends at 1.5 s.
    Returns, for each turn, the seconds from its end to Axo's words and to Axo's voice."""
    tid = call("POST", "/talks", json={"title": "The Cabuliwallah"})["id"]
    waits = []
    for n, sound in enumerate(sounds):
        quiet = time.perf_counter() - 0.6  # the last word was 0.6 s ago
        text = call("POST", f"/talks/{tid}/hear", files={"file": ("clip", sound)})["text"]
        time.sleep(max(0, quiet + 1.5 - time.perf_counter()))
        turn = call("POST", f"/talks/{tid}/turns", json={"n": n, "text": text})
        words = time.perf_counter() - quiet - 1.5
        with web.stream("GET", f"/talks/{tid}/turns/{n}/audio") as r:
            voice, size = 0.0, 0
            for piece in r.iter_bytes():
                voice = voice or time.perf_counter() - quiet - 1.5
                size += len(piece)
        waits.append((words, voice))
        print(f"     {words:4.1f} s words, {voice:4.1f} s voice ({size / 48_000:.1f} s long) | {text} -> {turn['reply']}", flush=True)
    kept = call("GET", f"/talks/{tid}")["turns"]
    check("The whole talk is saved", len(kept) == len(sounds) and all(t["reply"] for t in kept))
    return waits


def lumen(sound: bytes) -> None:
    """Doubts about the one part read so far: explained, said aloud, and nothing given away."""
    book = next(b["id"] for b in call("GET", "/books") if b["library_slug"] == "kabuliwala")
    heard = call("POST", f"/books/{book}/doubts/hear", files={"file": ("clip", sound)})["text"]
    check("Dictate wrote a doubt down", heard, heard)
    start = time.time()
    doubt = call("POST", f"/books/{book}/doubts", json={"question": "Mini usse itna darti kyun hai?"})
    check("Lumen explained it, with the line from the page", doubt["found"] and doubt["quote"], f"{time.time() - start:.1f} s: {doubt['answer']}")
    check("Lumen's answer has a voice", len(call("GET", f"/doubts/{doubt['id']}/audio")["bytes"]) > 10_000)
    later = call("POST", f"/books/{book}/doubts", json={"question": "काबुलीवाला जेल क्यों जाता है?"})  # it happens in a part nobody has read yet
    check("Lumen gave nothing away", not later["found"], later["answer"])


def classic() -> None:
    """A novel in an Indian language, found in English letters and opened whole."""
    match = call("POST", "/library/find", json={"title": "Debdas", "author": "Sarat Chandra Chattopadhyay"})["matches"][0]
    start = time.time()
    book = call("POST", "/library/open", json={"ref": match["ref"]})
    text = call("GET", f"/library/{book['library_slug']}/1")
    check("A Bengali classic opens", text["title"] == "দেবদাস" and text["pages"][0], f"{time.time() - start:.1f} s, {text['sittings']} parts: {text['pages'][0][0][:60]}")


with ThreadPoolExecutor(3) as pool:  # one reader, three things at once: quicker, and a fair test of the server
    one, two, three = (f.result() for f in [pool.submit(f) for f in (sample, own_book, library)])
sealed = finish(three, "What does he really carry in that bag?")
print("     link to another book:", sealed["spark"])
turns = clips()
lumen(turns[1])
today = call("GET", "/today")
start = time.time()
asked = today["hook"] or call("POST", f"/books/{today['active_book']['id']}/hook")
check("A question about the next part is waiting", asked and asked["question"].endswith("?"), f"{time.time() - start:.1f} s: {asked and asked['question']}")
classic()  # after the question: a book just opened becomes the one Home carries on with
with ThreadPoolExecutor(2) as pool:
    waits = [w for f in [pool.submit(talk, turns), pool.submit(talk, turns[5:] + turns[:5])] for w in f.result()]
for name, at, limit in (("words", 0, 1.5), ("voice", 1, 2.0)):
    took = sorted(w[at] for w in waits)
    check(f"Axo's {name} within {limit} s of the end of a turn, half the time", statistics.median(took) <= limit, f"median {statistics.median(took):.2f} s, slowest {took[-1]:.2f} s, of {len(took)} turns")

# What the server says it called.
products: set[str] = set()
for sid in (one, two, three):
    t = call("GET", f"/sessions/{sid}/trace")
    products |= {c["product"] for c in t["calls"]}
    print(f"     {sum(c['calls'] for c in t['calls'])} Sarvam calls, about Rs {t['total_inr']:.2f}")
check("Sarvam products really called, besides Axo's model and voice", len(products) >= 5, sorted(products))
call("DELETE", "/me")
check("The sample account is gone", web.get("/me").status_code == 401)
failed = [name for name, ok, _ in checks if not ok]
print(f"\n{len(checks) - len(failed)} of {len(checks)} passed" + (f". Failed: {failed}" if failed else ""))
sys.exit(bool(failed))
