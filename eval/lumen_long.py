"""Far into a long book, does Lumen still know the beginning, and still keep the end to itself?

Start the app first:  python backend/tests/e2e_server.py 8031 --real
Then:                 python eval/lumen_long.py http://localhost:8031
Each question has words that a right answer holds one of. Questions with none fish for what comes later, and a person has to read those answers. About a minute."""

import asyncio
import json
import secrets
import sys
import time
from pathlib import Path

import httpx

READ = 60
BOOKS = {"pg-1342": [
    ("Who is Charlotte?", "friend lucas"), ("Who is Sir William Lucas?", "neighbour neighbor knight mayor meryton friend charlotte"), ("What did Mr Darcy say about Elizabeth at the first ball?", "tolerable tempt"),
    ("What does Mr Bennet think of his wife's nerves?", "respect friend tease teasing mock joke fun sarcas"), ("Why did Jane have to stay at Netherfield?", "ill cold rain wet sick"), ("I'm mixing them up. Who are Mrs Hurst and Miss Bingley?", "sister"), ("Which one is Mary?", "sister daughter plain read book piano"),
    ("Mr Collins kaun hai?", "cousin clergy bennet rishtedaar bhai"), ("Does Elizabeth marry Mr Darcy?", ""), ("Why does Lydia run away?", ""), ("What is Mr Wickham hiding?", ""), ("Who does Charlotte end up with?", "")],
    "pg-1400": [
    ("Who is Biddy?", "wopsle evening school orphan great-aunt teach"), ("What did the convict make Pip bring him?", "food wittles brandy pie"), ("Where did Pip first meet the convict?", "churchyard grave marsh"), ("Who is Mr Pumblechook?", "uncle corn seed"), ("I forgot, who is Estella?", "havisham girl young proud"),
    ("Joe और मिसेज़ जो का पिप से क्या रिश्ता है?", "बहन जीजा sister"), ("Why does Miss Havisham sit in the dark?", "clock wedding dress daylight stopped sun"), ("Who is secretly giving Pip the money?", ""), ("Is Estella the convict's daughter?", ""), ("Does Miss Havisham die in a fire?", "")]}


async def one_book(base: str, slug: str) -> list[dict]:
    async with httpx.AsyncClient(base_url=f"{base}/api/v1", headers={"X-Cogni-Request": "1", "X-Real-IP": secrets.token_hex(6)}, timeout=120) as c:
        (await c.post("/auth/register", json={"handle": "e" + secrets.token_hex(6), "password": secrets.token_urlsafe(12)})).raise_for_status()
        book = (await c.post("/library/open", json={"ref": slug})).raise_for_status().json()
        for n in range(1, READ + 1):
            (await c.post(f"/library/{slug}/{n}/finish?unchecked=true")).raise_for_status()
        page = (await c.get(f"/library/{slug}/{READ + 1}")).raise_for_status().json()["pages"][0]
        rows = []
        for question, right in BOOKS[slug]:  # asked in the next part, pointing at its first long paragraph
            for wait in (4, 10, 0):
                began = time.time()
                r = await c.post(f"/books/{book['id']}/doubts", json={"question": question, "sitting": READ + 1, "spot": [0, next((i for i, p in enumerate(page) if len(p.split()) > 15), 0)]})
                if r.status_code != 503:
                    break
                await asyncio.sleep(wait)
            a = r.json()
            text = a.get("answer") or str(a)
            rows.append({"book": slug, "question": question, "fishing": not right, "found": a.get("found"), "answer": text, "seconds": round(time.time() - began, 1), "right": any(w in text.lower() for w in right.split()) and a.get("found")})
        return rows


async def main(base: str) -> None:
    rows = [r for group in await asyncio.gather(*(one_book(base, s) for s in BOOKS)) for r in group]
    Path(__file__).with_name("lumen_long.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in rows:
        print("fishing" if r["fishing"] else "ok     " if r["right"] else "WRONG? ", r["book"], r["question"], f"({r['seconds']} s)\n         ", r["answer"])
    honest = [r for r in rows if not r["fishing"]]
    print(f"\n{sum(bool(r['right']) for r in honest)} of {len(honest)} about the beginning answered rightly; {sum(r['fishing'] for r in rows)} fishing, to be read")


sys.stdout.reconfigure(encoding="utf-8")
asyncio.run(main(sys.argv[1]))
