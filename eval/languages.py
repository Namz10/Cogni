"""Does the whole loop work in each language? Live, about Rs 5. Writes eval/languages.json.

For each language: Sarvam Translate writes a two-sentence retelling, Bulbul speaks it, Saaras transcribes it, Prism judges it against
an idea it contains, one it contradicts and one it leaves out, and the student asks a question back.
The voice is synthetic and the text is machine-translated, so this shows that a language works, not how accurate it is with real readers.
"""

import asyncio

from _live import run, save

from app.agents.student import StudentContext, ask  # noqa: E402
from app.domain.evidence import judge  # noqa: E402
from app.domain.text import spoken_language  # noqa: E402
from app.sarvam import prism, stt, translate, tts  # noqa: E402
from app.sarvam.gateway import Caller  # noqa: E402

RETELLING = "People do wrong because they do not know good from evil. We are born to fight each other."
IDEAS = [
    {"id": "recalled", "text": "People do wrong because they do not know what is good and evil.", "quote": "All these things happen to them by reason of their ignorance of what is good and evil"},
    {"id": "contradicted", "text": "People are made to work together.", "quote": "we are made for co-operation, like feet, like hands, like eyelids"},
    {"id": "absent", "text": "A person is flesh, breath and a ruling part.", "quote": "it is a little flesh and breath, and the ruling part"}]


async def one(lang: str) -> dict:
    me = Caller()
    try:
        said = RETELLING if lang == "en-IN" else await translate.from_english(me, RETELLING, lang)
        heard = await stt.transcribe(me, await tts.speak(me, said, lang), "mp3")
        scores, turn = await asyncio.gather(
            prism.judge_ideas(me, book_title="Meditations", lens="absorb", retelling=heard.text, ideas=IDEAS),
            ask(me, StudentContext("Meditations", (heard.text,), "What does the writer say about working with others?"), lang))
    except Exception as e:  # noqa: BLE001 - a language that fails is a result
        return {"lang": lang, "works": False, "error": f"{type(e).__name__}: {e}"}
    labels = {i["id"]: judge(scores[i["id"]]).label for i in IDEAS}
    replied_in = spoken_language(turn.question, lang) == lang
    return {"lang": lang, "works": all(k == v for k, v in labels.items()) and replied_in and heard.lang == lang, "said": said, "heard": heard.text, "detected": heard.lang,
            "labels": labels, "question": turn.question, "question_in_language": replied_in}


async def main() -> None:
    rows = await asyncio.gather(*(one(lang) for lang in tts.VOICES))
    save("languages.json", rows)
    for r in rows:
        print("works " if r["works"] else "FAILED", r["lang"], r.get("error") or f"{r['labels']} detected {r['detected']}\n    heard: {r['heard']}\n    asked: {r['question']}")


run(main())
