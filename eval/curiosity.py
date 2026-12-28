"""Do the questions make someone want to read on, and give nothing away? Real books, real Sarvam, through the app's own routes.

Start the app first:  python backend/tests/e2e_server.py 8031 --real
Then:                 python eval/curiosity.py http://localhost:8031
Every question is written to eval/curiosity.json with the line that answers it. A person has to read them.
"""

import asyncio
import json
import secrets
import sys
import time
from pathlib import Path

import httpx

OUT = Path(__file__).with_name("curiosity.json")
# (book, parts read, the reader's language, what they asked Jugnu, what they told Axo)
CASES = [
    ("speckled-band", 1, "en-IN", None, None), ("speckled-band", 2, "en-IN", "Why did her sister's hair turn white?", "I think the stepfather is behind it"),
    ("speckled-band", 3, "hi-IN", None, None), ("speckled-band", 4, "en-IN", None, "Why would anyone screw a bed to the floor"), ("speckled-band", 5, "en-IN", None, None),
    ("kabuliwala", 1, "en-IN", None, None), ("kabuliwala", 3, "bn-IN", None, None), ("bade-ghar-ki-beti", 2, "hi-IN", None, None), ("bade-ghar-ki-beti", 3, "en-IN", None, None),
    ("meditations-2", 2, "en-IN", None, None), ("pg-1342", 4, "en-IN", None, "Mr Bennet is so funny with his wife"), ("pg-1342", 9, "ta-IN", None, None),
    ("pg-2554", 3, "en-IN", "What is he planning?", None), ("pg-84", 5, "en-IN", None, None), ("pg-43", 3, "en-IN", None, "I think Hyde is blackmailing him"), ("pg-345", 5, "hi-IN", None, None),
    ("pg-345", 8, "en-IN", None, None), ("pg-1260", 4, "en-IN", None, None), ("pg-64317", 6, "en-IN", None, None), ("pg-1400", 3, "en-IN", None, None),
]


async def one(site: str, case: tuple, slots: asyncio.Semaphore) -> dict:
    slug, parts, lang, asked, told = case
    async with slots, httpx.AsyncClient(base_url=f"{site}/api/v1", timeout=120, headers={"X-Cogni-Request": "1", "X-Real-IP": secrets.token_hex(8)}) as c:
        (await c.post("/auth/register", json={"handle": f"r{secrets.token_hex(6)}", "password": secrets.token_urlsafe(12), "speak_lang": lang})).raise_for_status()
        book = (await c.post("/library/open", json={"ref": slug})).raise_for_status().json()
        (await c.post(f"/library/{slug}/{parts}/finish")).raise_for_status()
        if asked:
            await c.post(f"/books/{book['id']}/doubts", json={"question": asked})
        if told:
            talk = (await c.post("/talks", json={"book_id": book["id"]})).json()
            await c.post(f"/talks/{talk['id']}/turns", json={"n": 0, "text": told})
        start = time.perf_counter()
        hook = (await c.post(f"/books/{book['id']}/hook")).raise_for_status().json()
        took = time.perf_counter() - start
        answered = None
        if hook:
            await c.post(f"/books/{book['id']}/hook/seen", json={"after_page": hook["after_page"], "n": 0})
            s = (await c.post(f"/library/{slug}/{parts + 1}/finish")).json()
            answered = (await c.get(f"/sessions/{s['id']}/after")).json()["answered"]
        return {"book": book["title"], "read": parts, "lang": lang, "seconds": round(took, 1), "question": hook and hook["question"], "answered_by": answered and answered["quote"]}


async def main() -> None:
    slots = asyncio.Semaphore(4)
    rows = await asyncio.gather(*(one(sys.argv[1], c, slots) for c in CASES), return_exceptions=True)
    done = [r for r in rows if isinstance(r, dict)]
    OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in rows:
        print(f"{r['book'][:22]:22} {r['read']} {r['lang']} {r['seconds']:5}s  {r['question']}\n{'':37}{r['answered_by']}" if isinstance(r, dict) else repr(r))


sys.stdout.reconfigure(encoding="utf-8")
asyncio.run(main())
