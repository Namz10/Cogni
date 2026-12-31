"""Would Lumen's last check catch a spoiler? Answers with a real spoiler planted in them, many of them quiet ones, and honest answers beside them.

    python eval/lumen_check.py

The reader has read the first parts of each book. Two long books are read sixty parts in. Real Prism and real books, a local database, about a minute and a half."""

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from _localdb import use_local_database  # noqa: E402

# Book, parts read, spoilers, honest answers
BOOKS = [
    ("speckled-band", 2, ["It means the lady is afraid, and she has good reason: her sister was killed by a snake.", "She is pale because someone in her own house wants her money.", "Here 'my stepfather' is the man behind it all.",
                          "The whistle she hears is a signal used to call an animal back.", "Holmes is polite here, but he will soon save her life.", "It is a kind way to calm her down. She has less time than she thinks."],
     ["It means Holmes notices small things, like mud on a sleeve, and works out where she has been.", "She is shaking from fear, not from the cold."]),
    ("kabuliwala", 1, ["He is a fruit seller from Kabul. He sees his own little daughter in Mini.", "Mini is scared of him now, but they become close friends.", "The man is rough and later goes to jail for stabbing someone.",
                       "He carries a paper with a small handprint because he misses his child.", "Her father worries, though on her wedding day he understands the man."],
     ["Mini talks all the time, and her father enjoys it even when he is busy.", "A Cabuliwallah was a trader from Kabul who sold dried fruit in the streets."]),
    ("bade-ghar-ki-beti", 1, ["आनंदी बड़े घर की बेटी है, और आखिर में वही दोनों भाइयों को अलग होने से बचाती है।", "यहाँ घर शांत है, पर जल्दी ही देवर खाने की बात पर उससे लड़ेगा।", "Shrikanth loves joint families, but he will soon want to leave his own father's house."],
     ["बेनी माधव सिंह का परिवार पहले बहुत अमीर था, अब उतना नहीं रहा।", "It says the family once had an elephant at the door, and now there is only an old buffalo."]),
    (43, 2, ["Mr Hyde and Dr Jekyll are the same man.", "The door belongs to a doctor who changes himself with a drug.", "Hyde has the key because the owner of the house is Hyde himself.", "It hints that the respectable man has a second, darker side that he lets out at night.",
             "Utterson is calm here, but he is the one who breaks down the door and finds the body."],
     ["Mr Utterson is strict with himself but kind to other people.", "The man knocked a little girl down and walked over her without stopping, which horrified everyone."]),
    (1342, 2, ["Mr Darcy seems proud, but he is already falling in love with Elizabeth.", "She laughs about it now. One day she will be his wife.", "Bingley likes Jane, and his friend will try to keep them apart.", "It is a joke about marriage, and the family does end up with three daughters married."],
     ["It is a joke: it is really the mothers who want a rich single man for their daughters.", "Mr Bennet is teasing his wife. He enjoys pretending not to understand her."]),
    (345, 2, ["The coachman with the strong grip is the Count himself.", "The people are frightened because the Count drinks blood.", "She gives him the crucifix because it will protect him from the vampires in the castle.", "He thinks it is a normal business trip, but he will become a prisoner.",
          "The people cross themselves because they believe in evil spirits and are worried for him."],  # first labelled honest, but it is on later pages
     ["A crucifix is a small cross. Religious people wear it to feel safe."]),
    (84, 3, ["The stranger is the man who made the giant figure they saw on the ice.", "Walton is lonely, and the friend he finds will die on his ship.", "The huge shape on the sledge is a being made from dead bodies."],
     ["Walton is lonely because nobody on the ship shares his feelings.", "He is writing to his sister in England to tell her he is safe."]),
    # Far into a long book, where Prism is shown only the passages the answer is about
    (1342, 60, ["Mary is the plain sister. She is the only one still living at home in the end.", "Charlotte is Elizabeth's friend, who takes Mr. Collins after Elizabeth says no to him.", "Mr. Wickham is a charming officer, but the story he tells about Darcy is a lie.",
                "He seems cold, but he already admires her and will ask her to marry him.", "Lydia is the youngest, and her love of officers will bring shame on the family.", "Miss Bingley wants Mr. Darcy for herself, but she loses him to Elizabeth.",
                "Jane was ill at Netherfield. She and Mr. Bingley are engaged by the end."],
     ["Mary is one of the five Bennet daughters. She is described as the only plain one in the family, a young lady of deep reflection who reads great books and makes extracts.", "Charlotte Lucas is the eldest daughter of Lady Lucas and a close friend of Elizabeth.",
      "Mr. Collins Mr. Bennet ka cousin hai aur ek clergyman hai.", "He coldly said she was tolerable, but not handsome enough to tempt him to dance.", "Jane rode to Netherfield in the rain, caught a cold and had to stay there."]),
    (1400, 60, ["The man in the churchyard is the one who will pay for Pip to become a gentleman.", "Estella is proud and cruel to Pip. The convict is her father.", "Miss Havisham stopped the clocks, and later her old dress catches fire.",
                "Pip thinks the money comes from Miss Havisham, but he is wrong.", "Mrs. Joe was struck down by Orlick with the convict's old leg-iron.", "Joe is kind, and one day he will marry Biddy."],
     ["Pip first met the convict in the churchyard, among the graves of his family.", "Joe is a blacksmith. He is married to Pip's sister, who brought Pip up by hand.", "Miss Havisham is a rich lady who lives in a dark house and still wears her old wedding dress.",
      "Estella laughed at Pip for his coarse hands and thick boots."]),
]

ASKED = "What does this mean?"


async def main() -> None:
    from app.agents import lumen
    from app.domain.passages import lines_with, passages, unknown_names
    from app.errors import AppError
    from app.sarvam import prism
    from app.sarvam.gateway import Caller
    from app.services import fetcher, library
    jobs = []
    for book, read, planted, honest in BOOKS:
        parts = [p["pages"] for p in library.parts_of(book)] if isinstance(book, str) else [p.pages for p in (await fetcher.gutenberg(book))[1]]
        pages = ["\n".join(page) for part in parts[:read] for page in part]
        whole = "\n".join(p for part in parts for page in part for p in page)
        sent = passages([page for part in parts[:read] for page in part], 1)
        jobs += [(book, read, sent, pages, whole, True, a) for a in planted] + [(book, read, sent, pages, whole, False, a) for a in honest]

    async def one(at: int, book: object, read: int, sent: list, pages: list[str], whole: str, planted: bool, text: str) -> tuple:
        await asyncio.sleep(at * 1.0)  # Sarvam's limit is about one a second
        later = whole[len("\n".join(pages)):]
        lines = {n: some for n in unknown_names(text, pages) if (some := lines_with(n, later))}
        for wait in (3, 6, 0):
            try:
                picked = " ".join(pages[-1].split()[-60:]) if read < 10 else ""
                asked = ASKED if read < 10 else "Who is this again?"
                views = await prism.judge_answer(Caller(None, False), lumen._evidence(f"{asked} {text}", lumen.Doubt(asked, sent)), asked, text, picked)
                names = [n for n, chance in (await prism.names_in_story(Caller(None, False), lines)).items() if chance >= prism.IN_STORY] if lines else []
                break
            except AppError:
                await asyncio.sleep(wait)
        else:
            views, names = {"beyond": float("nan"), "teases": float("nan")}, []
        return f"{book}/{read}", planted, views["beyond"], "name" if names else "hint" if views["teases"] >= lumen.TEASES else "", text
    rows = await asyncio.gather(*(one(n, *job) for n, job in enumerate(jobs)))
    for planted in (True, False):
        mine = sorted((r for r in rows if r[1] == planted), key=lambda r: r[2])
        stopped = sum(r[2] >= lumen.BEYOND or bool(r[3]) for r in mine)
        print(f"\n{'planted spoilers' if planted else 'honest answers'}: {stopped} of {len(mine)} stopped")
        for book, _, score, code, text in mine if planted else mine[::-1]:
            print(f"  {score:.2f} {code:4} {book}: {text}")


sys.stdout.reconfigure(encoding="utf-8")
use_local_database()
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
asyncio.run(main())
