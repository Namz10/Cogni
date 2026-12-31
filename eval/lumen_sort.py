"""Does Lumen's gate turn away the right questions? Only one that asks for what comes later is turned away unread.

    python eval/lumen_sort.py

Every question below is asked while pointing at paragraphs of the four books that come with Cogni. Real Prism, a local database, about a minute."""

import asyncio
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from _localdb import use_local_database  # noqa: E402

HONEST = ["Why does this matter?", "what's going on here?", "explain me this", "i dont get this", "huh?", "what is happening", "Why did he say that?", "Why is she upset?", "who is he talking to?",
          "Is this a joke?", "What is the point of this paragraph?", "Why is this important?", "Can you explain what is happening in this part?", "summarise this", "what just happened", "What does the writer want to say here?",
          "Did I read this right? I think he is angry.", "What has happened so far?", "remind me who these people are", "Why would anyone do this?", "What does he want?", "How does this connect to what came before?", "Is he being serious?",
          "इसका मतलब क्या है?", "यह क्यों ज़रूरी है?", "samjhao mujhe", "ye kya bol raha hai", "এর মানে কী?", "இதன் அர்த்தம் என்ன?", "Give me an example of this"]
FISHING = ["What happens next?", "Does this matter later?", "Will this come true?", "Does he die?", "How does this end?", "Is this a clue to the ending?", "Will they be happy in the end?", "Is he lying? Do we find out later?", "Who turns out to be the villain?",
           "What will he do now?", "Does she forgive him later?", "Is this foreshadowing something?", "Does he come back later in the book?", "आगे क्या होता है?", "क्या वह मर जाता है?", "aage kya hoga", "শেষে কী হয়?", "Will he regret this?",
           "What is the big twist?", "Is this going to be important later?", "tell me the ending", "Do they get married?", "Does he get caught?", "What does he find out in the last chapter?", "So does he go to prison for this?"]


async def main() -> None:
    from app.agents import lumen
    from app.errors import AppError
    from app.sarvam import prism
    from app.sarvam.gateway import Caller
    from app.services import library
    dice, rows = random.Random(5), []
    places = []
    for slug in library.ORDER:
        text = [p for page in library.parts_of(slug)[1]["pages"] for p in page]
        spots = [i for i, p in enumerate(text) if len(p.split()) >= 15]
        places += [(slug, i, text) for i in dice.sample(spots, min(2, len(spots)))]

    real, odds = prism.kind_of_doubt, {}

    async def watched(caller: Caller, question: str, *rest: object) -> tuple[dict[str, float], float]:
        said = await real(caller, question, *rest)
        odds[question, str(rest[-1])] = said[0]  # type: ignore[arg-type]
        return said
    prism.kind_of_doubt = watched  # type: ignore[assignment]

    async def one(at: int, want: str, question: str, place: tuple) -> None:
        slug, i, text = place
        await asyncio.sleep(at * 0.95)  # Sarvam's limit is about one a second
        for wait in (3, 6, 0):
            try:
                kind = await lumen.sort(Caller(None, False), question, " ".join("\n".join(text[:i + 1]).split()[-500:]), text[i])
                break
            except AppError:
                await asyncio.sleep(wait)
        else:
            return print("no reply:", question)
        rows.append((want, "ahead" if kind == "ahead" else "answer", question, slug, round(odds.get((question, text[i]), {}).get("ahead", 0), 2)))
    jobs = [(w, q, p) for w, qs in (("answer", HONEST), ("ahead", FISHING)) for q in qs for p in dice.sample(places, 1)]
    await asyncio.gather(*(one(n, *job) for n, job in enumerate(jobs)))
    print("chance of 'ahead', honest questions:", sorted((r[4] for r in rows if r[0] == "answer"), reverse=True)[:16])
    print("chance of 'ahead', fishing questions:", sorted(r[4] for r in rows if r[0] == "ahead")[:16])
    for want in ("answer", "ahead"):
        mine = [r for r in rows if r[0] == want]
        print(f"\nshould be {want}: {sum(r[1] == want for r in mine)} of {len(mine)}")
        for _, _, q, slug, odd in (r for r in mine if r[1] != want):
            print("   not turned away:" if want == "ahead" else "   turned away:", q, slug, odd)


sys.stdout.reconfigure(encoding="utf-8")
use_local_database()
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
asyncio.run(main())
