"""Do the book's key terms help Saaras (N5)? Term recall with and without them, live, under Rs 1. Writes eval/stt.json.

The voice is synthetic, so this is easier than a real reader on a phone. Put your own recordings in scratch/recordings/<name>.wav with the
names they should contain in <name>.txt, one per line, and they are scored as well.
"""

import asyncio

from _live import ROOT, run, save
from rapidfuzz import fuzz

from app.domain.text import normalise  # noqa: E402
from app.sarvam import stt, tts  # noqa: E402
from app.sarvam.gateway import Caller  # noqa: E402

CLIPS = [
    ("hi-IN", "Marcus Aurelius को Rusticus ने Epictetus की किताब दी थी। वो Carnuntum में Quadi के खिलाफ लड़ रहा था।", ["Aurelius", "Rusticus", "Epictetus", "Carnuntum", "Quadi"]),
    ("hi-IN", "Thoreau ने Walden pond के पास cabin बनाया, और Concord के लोग उससे Therien के बारे में पूछते थे।", ["Thoreau", "Walden", "Concord", "Therien"]),
    ("en-IN", "Raskolnikov tells Razumikhin nothing, but Porfiry already suspects him, and Svidrigailov heard it all.", ["Raskolnikov", "Razumikhin", "Porfiry", "Svidrigailov"]),
]


def found(text: str, terms: list[str]) -> list[str]:
    said = normalise(text).replace(",", " ").replace(".", " ").split()
    return [t for t in terms if any(fuzz.ratio(normalise(t), w) >= 90 for w in said)]


async def one(name: str, audio: bytes, kind: str, terms: list[str]) -> dict:
    plain, helped = await asyncio.gather(stt.transcribe(Caller(), audio, kind), stt.transcribe(Caller(), audio, kind, terms))
    return {"clip": name, "terms": terms, "without": {"found": found(plain.text, terms), "text": plain.text}, "with": {"found": found(helped.text, terms), "text": helped.text}}


async def main() -> None:
    async def synthetic(n: int, lang: str, text: str, terms: list[str]) -> dict:
        return await one(f"synthetic_{n}", await tts.speak(Caller(), text, lang), "mp3", terms)

    own = [one(w.stem, w.read_bytes(), "wav", w.with_suffix(".txt").read_text(encoding="utf-8").split("\n")) for w in sorted((ROOT / "scratch" / "recordings").glob("*.wav"))]
    rows = await asyncio.gather(*(synthetic(n, *c) for n, c in enumerate(CLIPS, 1)), *own)
    save("stt.json", rows)
    for r in rows:
        print(r["clip"], f"without {len(r['without']['found'])}/{len(r['terms'])}, with {len(r['with']['found'])}/{len(r['terms'])}\n   ", r["without"]["text"], "\n   ", r["with"]["text"])
    print("total:", {k: sum(len(r[k]["found"]) for r in rows) for k in ("without", "with")}, "of", sum(len(r["terms"]) for r in rows))


run(main())
