"""The whole loop on a running Cogni, as a visitor meets it: every Sarvam product, on real calls.

Usage: python scripts/e2e_live.py [address]. Default: the live site. Takes under a minute and costs about Rs 2.50.
It uses a sample account, which deletes itself. It never creates a username or password.
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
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



def sample() -> str:
    """Speech, verdicts, Axo's question, a voice, a sealed takeaway."""
    sid = call("GET", "/today")["open_session"]["id"]
    call("POST", f"/sessions/{sid}/audio?seq=0", files={"file": ("clip", (ROOT / "frontend/public/sample-retelling.mp3").read_bytes())})
    call("POST", f"/sessions/{sid}/retell", json={"chunks": 1})
    _, took = until(sid, {"your_turn", "no_verdicts", "done"})
    report = call("GET", f"/sessions/{sid}/report")
    check("Saaras wrote the speech down", report["transcript"], report["transcript"])
    check("Prism gave verdicts", report["items"], [i["label"] for i in report["items"]])
    check("Axo asked", report["questions"], f"{took:.1f} s after the recording: {report['questions'][0]['question'] if report['questions'] else ''}")
    voice = call("GET", f"/sessions/{sid}/questions/0/audio").get("bytes", b"")
    check("Bulbul spoke the question", len(voice) > 2000, f"{len(voice)} bytes")
    call("POST", f"/sessions/{sid}/answers", json={"turn": 0, "text": "जो God से आता है वो सब providence से भरा है, मैंने पहले उल्टा बोल दिया था।"})
    finish(sid, "I will expect difficult people each morning and still work with them kindly.")
    return sid


def finish(sid: str, takeaway: str) -> dict:
    until(sid, {"your_turn", "done", "idle", "no_source", "no_verdicts"})
    if call("GET", f"/sessions/{sid}/status")["state"] == "probing":
        call("POST", f"/sessions/{sid}/student/stop")
    sealed = call("POST", f"/sessions/{sid}/seal", json={"takeaway": takeaway})
    check("Sealed", sealed["state"] == "sealed", sealed["takeaway"])
    return sealed


def own_book() -> str:
    """The reader's own book, with a photo of a page: Document AI and the Archivist."""
    book = call("POST", "/books", json={"title": "Walden", "author": "Henry David Thoreau", "book_lang": "en-IN"})
    sid = call("POST", "/sessions", json={"book_id": book["id"], "page_from": 98, "page_to": 99})["id"]
    call("POST", f"/sessions/{sid}/pages", files=[("files", ("page1", (ROOT / "eval/pages/02_walden_en.jpg").read_bytes()))], data={"page_nos": "98"})
    status, took = until(sid, {"done", "no_source", "idle"})
    check("Document AI read a page, 105B found ideas", status["ideas_count"], f"{status['ideas_count']} ideas in {took:.1f} s, {status['rejected_count']} refused")
    return sid


def library() -> str:
    """Read inside Cogni, close the book, tell it, and go on to the next part."""
    shelf = call("GET", "/library")
    check("Library is on the shelf", len(shelf) == 4, [(b["title"], b["sittings"]) for b in shelf])
    text = call("GET", "/library/kabuliwala/1")
    check("A sitting opens", len(text["pages"]) == 2, f"{text['words']} words")
    sid = call("POST", "/library/kabuliwala/1/finish")["id"]
    call("POST", f"/sessions/{sid}/retell", json={"text": "Mini चुप रह ही नहीं सकती, और उसके papa को उसका चुप रहना अजीब लगता है। वो काबुलीवाले से डरती है क्योंकि उसे लगता है bag में बच्चे हैं।"})
    _, took = until(sid, {"your_turn", "done", "no_verdicts"})
    report = call("GET", f"/sessions/{sid}/report")
    check("Library retelling checked", report["items"] and (report["questions"] or not report["hidden_count"]),
          f"{took:.1f} s: {[i['label'] for i in report['items']]}, {report['hidden_count']} waiting for Axo: {report['questions'][0]['question'] if report['questions'] else ''}")
    return sid


with ThreadPoolExecutor(3) as pool:  # one reader, three things at once: quicker, and a fair test of the server
    one, two, three = (f.result() for f in [pool.submit(f) for f in (sample, own_book, library)])
sealed = finish(three, "A father can love the very noise that everyone else in the house complains about.")
print("     link to another book:", sealed["spark"])

# What the server says it called.
products: set[str] = set()
for sid in (one, two, three):
    t = call("GET", f"/sessions/{sid}/trace")
    products |= {c["product"] for c in t["calls"]}
    print(f"     {sum(c['calls'] for c in t['calls'])} Sarvam calls, about Rs {t['total_inr']:.2f}")
check("Sarvam products really called", len(products) >= 6, sorted(products))
today = call("GET", "/today")
check("Today has the recap, in the reader's words", today["previously"] and today["previously"]["text"], today["previously"])
call("DELETE", "/me")
check("The sample account is gone", web.get("/me").status_code == 401)
failed = [name for name, ok, _ in checks if not ok]
print(f"\n{len(checks) - len(failed)} of {len(checks)} passed" + (f". Failed: {failed}" if failed else ""))
sys.exit(bool(failed))
