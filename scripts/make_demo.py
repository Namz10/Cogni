"""Record the retelling a visitor can use in the sample: part 1 of The Speckled Band. Costs under Rs 1.

Writes frontend/public/sample-retelling.mp3 (synthetic speech, and labelled so in the app) and prints what the real check makes of it.
"""

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "scripts")]
from app.agents import examiner  # noqa: E402
from app.db.pool import close_pool  # noqa: E402
from app.sarvam import stt, tts  # noqa: E402
from app.sarvam.gateway import Caller  # noqa: E402

# Says two ideas, gets one wrong on purpose, and leaves the rest out, so the result has something of each to show.
SAMPLE = ("Watson बताता है कि Holmes वैसे तो हमेशा late उठता है, पर उस दिन उसने Watson को सुबह-सुबह जगा दिया। एक young lady Holmes से मिलने आई थी, "
          "और वो बहुत घबराई हुई थी। जब दोनों नीचे गए, तो वो सफ़ेद कपड़ों में बैठी थी, और उसका चेहरा खुला था।")


async def main() -> None:
    caller = Caller()
    book = json.loads((ROOT / "backend/app/library/speckled-band.json").read_text(encoding="utf-8"))
    part = book["parts"][0]
    audio = await tts.speak(caller, SAMPLE, "hi-IN")
    heard = await stt.transcribe(caller, audio, "mp3", part["keyterms"])
    print("heard:", heard.text)
    found = await examiner.examine(caller, book_title=book["title"], lens=book["lens"], retelling=heard.text, ideas=[{**i, "id": str(n)} for n, i in enumerate(part["ideas"])])
    for f in found:
        print(f"  {f.judgement.label:13} {f.judgement.probability:.2f} | {part['ideas'][int(f.idea_id)]['text'][:70]} | {f.excerpt} | {f.note}")
    (ROOT / "frontend/public/sample-retelling.mp3").write_bytes(audio)
    await close_pool()


sys.stdout.reconfigure(encoding="utf-8")
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
from _localdb import use_local_database  # noqa: E402

use_local_database()
asyncio.run(main())
