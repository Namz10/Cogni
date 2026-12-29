"""Can a reader ask Lumen out loud in each language, about a photo of their own page? Live, about Rs 6. Writes eval/doubts_voice.json.

Start the app first:  python backend/tests/e2e_server.py 8031 --real
Then:                 python eval/doubts_voice.py http://localhost:8031
A photo of a page is added to a new book. For each language, Sarvam Translate writes the doubt, Bulbul speaks it, and the app does the rest: Dictate hears
it, Lumen answers, Bulbul reads the answer out. The voices are synthetic, so this shows that a language works, not how well real readers are heard.
"""

import asyncio
import secrets
import sys
import time

import httpx
from _live import ROOT, run, save

from app.domain.text import spoken_language  # noqa: E402
from app.sarvam import translate, tts  # noqa: E402
from app.sarvam.gateway import Caller  # noqa: E402

DOUBT = "The writer says we are made to work together, like feet and hands. What does he mean?"
MIXED = {"hi-IN": "Writer ne feet aur hands ka example kyun diya hai?", "ta-IN": "Intha page-la busybody-na enna meaning?"}  # as people really type


async def spoken(c: httpx.AsyncClient, book: str, lang: str, gate: asyncio.Semaphore) -> dict:
    me = Caller()
    async with gate:
        said = DOUBT if lang == "en-IN" else await translate.from_english(me, DOUBT, lang)
        voice = await tts.speak(me, said, lang)
        began = time.time()
        heard = await c.post(f"/books/{book}/doubts/hear", files={"file": ("doubt.mp3", voice)})
        text = heard.json().get("text", "")
        a = (await c.post(f"/books/{book}/doubts", json={"question": text or said})).json()
        took = round(time.time() - began, 1)
        sound = await c.get(f"/doubts/{a['id']}/audio") if "id" in a else None
    answered_in = spoken_language(a.get("answer", ""), lang)
    return {"lang": lang, "works": heard.status_code == 200 and bool(a.get("found")) and answered_in == lang and sound is not None and len(sound.content) > 10_000,
            "said": said, "heard": text, "answer": a.get("answer") or a, "answered_in": answered_in, "seconds": took, "voice_kb": round(len(sound.content) / 1000) if sound else 0}


async def main() -> None:
    async with httpx.AsyncClient(base_url=f"{sys.argv[1]}/api/v1", headers={"X-Cogni-Request": "1", "X-Real-IP": secrets.token_hex(6)}, timeout=120) as c:
        (await c.post("/auth/register", json={"handle": "e" + secrets.token_hex(6), "password": secrets.token_urlsafe(12)})).raise_for_status()
        book = (await c.post("/books", json={"title": "Meditations", "author": "Marcus Aurelius", "book_lang": "en-IN", "lens": "absorb", "hunt_question": None})).json()["id"]
        none_yet = (await c.post(f"/books/{book}/doubts", json={"question": DOUBT})).json()
        print("before any page is added:", none_yet)
        began = time.time()
        photo = (ROOT / "eval" / "pages" / "01_meditations_en.jpg").read_bytes()
        (await c.post(f"/books/{book}/doubts/pages", files=[("files", ("page.jpg", photo))], data={"page_nos": "43"})).raise_for_status()
        while (room := (await c.get(f"/books/{book}/doubts")).json())["reading"]:
            await asyncio.sleep(2)
        print(f"photo read in {time.time() - began:.0f} s, pages {room['pages']}, unreadable {room['unreadable']}")
        gate = asyncio.Semaphore(4)
        rows = list(await asyncio.gather(*(spoken(c, book, lang, gate) for lang in tts.VOICES)))
        for lang, question in MIXED.items():
            a = (await c.post(f"/books/{book}/doubts", json={"question": question})).json()
            rows.append({"lang": lang, "works": bool(a.get("found")), "typed": question, "answer": a.get("answer") or a})
    save("doubts_voice.json", rows)
    for r in rows:
        print("works " if r["works"] else "FAILED", r["lang"], r.get("seconds", ""), "\n   heard:", r.get("heard") or r.get("typed"), "\n   Lumen:", r["answer"])


run(main())
