"""Build the demo's seed data by running the real pipeline once on the Meditations page. Costs about Rs 1.

Writes backend/app/demo/meditations.json, frontend/public/sample-pages.txt and frontend/public/sample-retelling.mp3 (synthetic speech, and labelled so in the app).
"""

import asyncio
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.agents import archivist, examiner  # noqa: E402
from app.db.pool import close_pool  # noqa: E402
from app.sarvam import docai, stt, tts  # noqa: E402
from app.sarvam.gateway import Caller  # noqa: E402
from app.services import uploads  # noqa: E402

PAGES = (12, 13)  # printed numbers for the two halves of the passage
# Says two ideas, gets one backwards on purpose, and leaves the rest out, so the report has something of each to show.
SAMPLE = ("सुबह उठकर Marcus खुद को याद दिलाता है कि आज मुझे busybody, ungrateful और arrogant लोग मिलेंगे। फिर वो कहता है कि इंसान बस थोड़ा सा flesh, "
          "थोड़ी सी साँस और एक ruling part है। और gods से जो कुछ भी आता है, उसमें कोई providence नहीं होती, सब बस random है।")
OUT = ROOT / "backend" / "app" / "demo" / "meditations.json"


async def read_pages(caller: Caller) -> dict:
    text = (ROOT / "eval" / "passages" / "01_meditations_en.txt").read_text(encoding="utf-8")
    pdf = uploads.images_to_pdf([uploads.clean_image((ROOT / "eval" / "pages" / "01_meditations_en.jpg").read_bytes())])
    job = await docai.submit(caller, pdf, 1, "en-IN", f"demo-{time.time_ns()}")
    while not (s := await docai.status(caller, job)).finished:
        if s.failed:
            sys.exit(f"parse failed: {s.error_code}")
        await asyncio.sleep(1.5)
    read = (await docai.page_texts(caller, job))[1]
    cut = read.index("2. Whatever")
    ctx = archivist.Context(caller, {PAGES[0]: read[:cut], PAGES[1]: read[cut:]}, "absorb", None, [])
    print("archivist:", await archivist.extract(ctx, "Meditations"), "| source characters:", len(text), "read:", len(read))
    ideas = [asdict(i) for i in ctx.accepted]
    for i in ideas:
        print(f"  [{i['importance']}] p{i['page_no']} {i['text']}\n      {i['quote']}\n      cue: {i['cue']}")
    return {"book": {"title": "Meditations", "author": "Marcus Aurelius"}, "pages": PAGES, "keyterms": ctx.keyterms, "rejected_count": ctx.rejected_count,
            "trace": ctx.trace.steps, "sample_text": SAMPLE, "ideas": ideas}


async def main() -> None:
    """With --sample, keep the saved ideas and only record the retelling again."""
    caller = Caller()
    data = {**json.loads(OUT.read_text(encoding="utf-8")), "sample_text": SAMPLE} if "--sample" in sys.argv else await read_pages(caller)
    ideas = data["ideas"]
    audio = await tts.speak(caller, SAMPLE, "hi-IN")
    heard = await stt.transcribe(caller, audio, "mp3", data["keyterms"])
    print("heard:", heard.text)
    found = await examiner.examine(caller, book_title="Meditations", lens="absorb", retelling=heard.text, ideas=[{**i, "id": str(n)} for n, i in enumerate(ideas)])
    for f in found:
        print(f"  {f.judgement.label:13} {f.judgement.probability:.2f} | {ideas[int(f.idea_id)]['text'][:70]} | {f.excerpt} | {f.note}")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (ROOT / "frontend" / "public").mkdir(exist_ok=True)
    (ROOT / "frontend" / "public" / "sample-pages.txt").write_text((ROOT / "eval" / "passages" / "01_meditations_en.txt").read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    (ROOT / "frontend" / "public" / "sample-retelling.mp3").write_bytes(audio)
    await close_pool()


sys.stdout.reconfigure(encoding="utf-8")
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
asyncio.run(main())
