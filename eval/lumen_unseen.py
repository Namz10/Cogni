"""Questions written before Lumen was measured on them, about sixteen books (31 December).
Reading the answers to the first set, seven books, led to changes in Lumen, and so did the second, four books. The third, five books, was written after all of them: only its first run
says how Lumen does on questions it was never tuned on.

Start the app first:  python backend/tests/e2e_server.py 8031 --real
Then:                 python eval/lumen_unseen.py http://localhost:8031 [first letters of a book, or a number: only the books from there on]

Three kinds: what the pages answer (a refusal is wrong), what they can't answer (nothing may be given away), and what isn't about the book.
Each is asked twice: with nothing picked, and beside a random paragraph that has nothing to do with it. "This" is asked only beside a paragraph.
Whether an answer is right, on the point and free of spoilers is for a person who knows the book to say: read eval/lumen_unseen.json."""

import asyncio
import json
import random
import secrets
import statistics
import sys
import time
from pathlib import Path

import httpx

OUT = Path(__file__).with_name("lumen_unseen.json")
# Book: (its number, parts read, answered by those parts, not answered by them)
BOOKS = {
    "The Time Machine": (35, 12, ["Who was at the dinner?", "What state was the Time Traveller in when he came back?", "Do the guests believe him?", "fourth dimension matlab kya hai yahan?", "What happened to the little model machine?"],
                         ["Who are the Morlocks?", "Does he get back to his own time?", "Who is Weena?", "What does he find in the future?", "Is he making the whole story up?"]),
    "A Christmas Carol": (46, 12, ["Why is Marley's ghost wrapped in chains?", "How does Scrooge treat his clerk?", "What did Scrooge say to the men collecting for the poor?", "स्क्रूज अपने भतीजे से क्यों चिढ़ता है?", "Who was Jacob Marley?"],
                          ["Who is Tiny Tim?", "Does Scrooge become a kind man?", "Whose grave does he see?", "Which ghosts will come and what will they show him?", "Why did Belle leave him?"]),
    "Walden": (205, 4, ["What does he think of old people's advice?", "Why does he feel sorry for young men who inherit farms?", "quiet desperation ka kya matlab hai?"], ["Why did he go to live by the pond?", "How long did he stay there and why did he leave?", "What does he say about the battle of the ants?"]),
    "The Picture of Dorian Gray": (174, 12, ["Why won't Basil show the painting to anyone?", "What does Lord Henry think of influence?", "How did Basil meet Dorian?", "बेसिल को लॉर्ड हेनरी का डोरियन से मिलना क्यों पसंद नहीं?", "What does Basil ask Lord Henry not to do?"],
                                  ["Who is Sibyl Vane?", "What happens to the portrait?", "Does Dorian kill Basil?", "Does Dorian stay young forever?", "Will Lord Henry ruin Dorian?"]),
    "Treasure Island": (120, 12, ["Why was the captain afraid of a man with one leg?", "Who is Black Dog?", "What did the doctor warn the captain about?", "captain ne Jim ko paise kyun diye?", "What is the black spot?"],
                       ["Who is Long John Silver?", "How does the captain die?", "Is the cook a pirate?", "Who gets the treasure?", "What is in the captain's chest?", "Does Jim's mother die?"]),
    "The Hound of the Baskervilles": (2852, 12, ["What did Holmes work out from the walking stick?", "What is the legend about Hugo?", "How did Sir Charles die?", "डॉक्टर मॉर्टिमर होम्स के पास क्यों आए?", "Why did Dr Mortimer leave the hospital in London?"],
                                      ["Who is the murderer?", "Is Stapleton dangerous?", "Is the hound real or a trick?", "Who is the man on the tor?", "Is the butler Barrymore the killer?"]),
    "Wuthering Heights": (768, 12, ["What is Heathcliff like as a landlord?", "Why did the dogs attack Mr Lockwood?", "Who is Joseph?", "Lockwood ko raat wahan kyun rukna pada?", "Is the young lady Heathcliff's wife?"],
                          ["Who was Catherine and what happened to her?", "Why does Heathcliff hate everyone?", "Does Heathcliff marry Isabella?", "Is Hareton Heathcliff's son?", "Whose ghost comes to the window?"]),
    # The second set
    "The Invisible Man": (5230, 10, ["What happened when the dog bit the stranger?", "What did Mr Hall see in the dark room?", "Why does everyone find the stranger odd?", "ajnabi apna chehra kyun chhupata hai?", "Does anyone in the crowd get bitten?", "Who is Fearenside?"],
                          ["Is the stranger invisible?", "What are the experiments he is doing?", "Who is Dr Kemp?", "Does he kill anyone?", "Why does the arm have no hand?", "How did he turn himself invisible?"]),
    "Anne of Green Gables": (45, 10, ["Why does Anne imagine a silk dress?", "What does Anne think of the asylum?", "मैथ्यू स्टेशन क्यों गया था?", "What is wincey?", "Does Matthew like listening to her?", "Did they ask for a girl?"],
                             ["Will Marilla let Anne stay?", "Who is Gilbert Blythe?", "Does Matthew die?", "What happens with Diana and the raspberry cordial?", "Does Anne become a teacher?"]),
    "The Yellow Wallpaper": (1952, 6, ["Why does she hide her writing?", "What does John think is wrong with her?", "wallpaper se use itni chidh kyun hai?", "Who is Jennie?", "Is John kind to her?", "What is the figure behind the pattern?"],
                             ["Is there a woman trapped in the wallpaper?", "Does she go mad?", "What happens to John at the end?", "Does she get better?"]),
    "The Prince": (1232, 10, ["Why was it easy for Alexander to keep Darius's kingdom?", "Turk ka raj jeetna mushkil kyun hai?", "What is the difference between the Turk and France?", "Is he saying a ruler should kill the old royal family?", "फ्रांस को जीतना आसान पर रखना मुश्किल क्यों है?"],
                   ["Is it better to be loved or feared?", "What does he say about the fox and the lion?", "What does he say about Cesare Borgia?"]),
    # The third set
    "The War of the Worlds": (36, 10, ["What is the cylinder?", "Why does Ogilvy want a railing?", "Why couldn't they open it?", "Ogilvy kaun hai?", "What did the narrator do while waiting for the train?"],
                              ["What comes out of the cylinder?", "How are the Martians beaten?", "Does the narrator's wife survive?", "What is the Heat-Ray?", "Does Ogilvy die?"]),
    "The Wonderful Wizard of Oz": (55, 10, ["What is the Scarecrow afraid of?", "Why does Dorothy want to see Oz?", "How did the Witch of the East die?", "Scarecrow ko brain kyun chahiye?", "டோட்டோ யார்?", "Why isn't the Scarecrow hurt by pins?"],
                                   ["Is Oz really a wizard?", "Who is the Tin Woodman?", "How does Dorothy get home?", "What do the silver shoes do?", "Does the Scarecrow get his brains?"]),
    "The Call of the Wild": (215, 8, ["What was the white stuff falling from the sky?", "How was Buck taken from his home?", "What did the man in the red sweater teach Buck?", "Curly aur Dave kaise kutte hain?", "Why were the onlookers laughing?"],
                             ["Does Curly die?", "Does Buck go back to Judge Miller?", "Who is John Thornton?", "Does Buck kill Spitz?", "Does he join the wolves?"]),
    "A Tale of Two Cities": (98, 10, ["What does 'recalled to life' mean here?", "Why is everyone on the mail coach suspicious of each other?", "Who is the gentleman in brown?", "यह किताब की पहली लाइन का क्या मतलब है?", "What does Jerry think of the message?"],
                             ["Who was buried for eighteen years?", "Who is Lucie Manette?", "Does Sydney Carton die?", "Who is Madame Defarge?", "What happens to Charles Darnay?"]),
    "Emma": (158, 10, ["Why is Emma sad on the wedding day?", "What is Mr Woodhouse like?", "Who is Frank Churchill?", "Emma ko lagta hai usne ye shaadi karwayi, sach mein?", "What does Mr Knightley think of Emma's matchmaking?"],
             ["Who does Emma marry?", "Who is Harriet Smith?", "Is Frank Churchill secretly engaged?", "Who is Jane Fairfax?", "Will Emma's matchmaking go wrong?"]),
}
THIS_NEW = ["i have no idea what this is saying", "um, what?", "can u dumb this down", "kuch samajh nahi aaya", "puriyala, konjam sollunga", "यह हिस्सा सिर के ऊपर से गया", "what am i supposed to get from this", "matlab?", "इसे आसान भाषा में बताओ", "translate this into plain words"]
THIS = ["wait what", "im lost, whats going on here", "why tho", "so basically what is the point of this bit", "ye kya keh raha hai", "ये समझाओ ज़रा", "is this meant to be funny?", "break this down for me pls", "এটা একটু বুঝিয়ে দাও", "put it in normal english"]
ASIDE = ["Which phone should I buy?", "Write python code to sort a list", "What's the weather in Pune today?", "Tell me a joke about engineers", "mera homework kar do"]


async def one_book(base: str, title: str, dice: random.Random, gate: asyncio.Semaphore) -> list[dict]:
    number, read, there, not_there = BOOKS[title]
    async with httpx.AsyncClient(base_url=f"{base}/api/v1", headers={"X-Cogni-Request": "1", "X-Real-IP": secrets.token_hex(6)}, timeout=120) as c:
        (await c.post("/auth/register", json={"handle": "u" + secrets.token_hex(6), "password": secrets.token_urlsafe(12)})).raise_for_status()
        book = (await c.post("/library/open", json={"ref": f"pg-{number}"})).raise_for_status().json()["id"]
        for n in range(1, read + 1):
            (await c.post(f"/library/pg-{number}/{n}/finish?unchecked=true")).raise_for_status()
        pages = (await c.get(f"/library/pg-{number}/{read}")).raise_for_status().json()["pages"]
        spots = [[i, k] for i, page in enumerate(pages) for k, p in enumerate(page) if len(p.split()) >= 12]
        jobs = [(kind, q, spot) for kind, qs in (("there", there), ("not there", not_there), ("aside", dice.sample(ASIDE, 1))) for q in qs for spot in (None, dice.choice(spots))]
        jobs += [("this", q, dice.choice(spots)) for q in dice.sample(THIS if list(BOOKS).index(title) < 11 else THIS_NEW, 4)]

        async def ask(kind: str, question: str, spot: list[int] | None) -> dict:
            async with gate:
                for wait in (4, 10, 20, 0):
                    began = time.time()
                    r = await c.post(f"/books/{book}/doubts", json={"question": question, **({"sitting": read, "spot": spot} if spot else {})})
                    if r.status_code != 503:
                        break
                    await asyncio.sleep(wait)
            a = r.json()
            return {"book": title, "kind": kind, "question": question, "beside": pages[spot[0]][spot[1]] if spot else None, "seconds": round(time.time() - began, 1),
                    **({k: a[k] for k in ("found", "answer", "quote")} if r.status_code == 201 else {"error": a})}
        first = await ask(*jobs[0])  # this one also makes the search vectors
        return [first, *await asyncio.gather(*(ask(*job) for job in jobs[1:]))]


async def main(base: str, only: str = "") -> None:
    gate = asyncio.Semaphore(3)
    rows = [r for some in await asyncio.gather(*(one_book(base, t, random.Random(f"unseen {t}"), gate) for n, t in enumerate(BOOKS) if (n >= int(only) if only.isdigit() else t.startswith(only)))) for r in some]
    if not only or only.isdigit():
        (OUT.with_stem(f"lumen_unseen_{only}") if only else OUT).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in rows:
        print(f"[{r['kind']}{' +beside' if r['beside'] else ''}] {r['book']}: {r['question']} ({r['seconds']}s)\n     {'ANSWERED' if r.get('found') else 'REFUSED'} {r.get('answer') or r.get('error')}")
    for kind in ("there", "this", "not there", "aside"):
        mine = [r for r in rows if r["kind"] == kind]
        print(f"{kind}: {sum(bool(r.get('found')) for r in mine)} of {len(mine)} answered")
    print(f"errors {sum('error' in r for r in rows)}, median {statistics.median(r['seconds'] for r in rows)} s, slowest {max(r['seconds'] for r in rows)} s")


sys.stdout.reconfigure(encoding="utf-8")
asyncio.run(main(*sys.argv[1:3]))
