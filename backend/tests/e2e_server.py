"""The whole app on one local port, for browser tests: the built frontend, the real API and a real Postgres. Only Sarvam's servers are scripted.

python backend/tests/e2e_server.py [port] [--real]. Build the frontend first. With --real, Sarvam is real too, and costs money: scripts/e2e_live.py can then run against it. Nothing here is deployed: the control routes under /__test exist only in this file.
"""

import asyncio
import json
import logging
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "backend" / "tests")]
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8020
REAL = "--real" in sys.argv

import pgserver  # noqa: E402

# A new database every run. The last one was killed with its server, and mending it can take longer than making another.
for old in (ROOT / "scratch").glob(f"e2edb-{PORT}*"):
    shutil.rmtree(old, ignore_errors=True)
server = pgserver.get_server(ROOT / "scratch" / f"e2edb-{PORT}-{os.getpid()}", cleanup_mode="stop")
os.environ.update(DATABASE_URL=server.get_uri(), DATABASE_URL_DIRECT=server.get_uri(), CASSETTE="off", ENV="development")
if not REAL:
    os.environ.update(SARVAM_API_KEY="test-key-not-real", GLOBAL_DAILY_CAP_INR="1000")

import httpx  # noqa: E402
import uvicorn  # noqa: E402
from fake_sarvam import FakeSarvam, idea, tool_calls  # noqa: E402
from fastapi import Request  # noqa: E402
from fastapi.responses import FileResponse, Response  # noqa: E402
from sarvamai import AsyncSarvamAI  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db.migrate import migrate  # noqa: E402
from app.db.pool import transaction  # noqa: E402
from app.main import app  # noqa: E402
from app.sarvam.gateway import gateway  # noqa: E402
from app.services import fetcher, uploads  # noqa: E402

PAGE = "We are made for co-operation, like feet, like hands, like eyelids. To act against one another, then, is contrary to nature."
REPLIES = ("Oh, I like her already. Why is she so scared of him?", "Hm, that's sweet. What do you think he sees in her?", "I can picture that. Has a stranger ever surprised you like that?")
SAID = "Mini बहुत बातें करती है, and she is scared of the Cabuliwallah because of the bag he carries. फिर वो दोस्त बन गए।"

WONDER = ("What was so frightening about that big bag?", "Who was still awake when all the lamps went out?", "Why would anyone keep that promise for so long?")


class Sarvam(FakeSarvam):
    """Answers like a good day at Sarvam, at a pace that lets the waiting screens show."""

    pace = 0.35

    async def _handle(self, request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(self.pace)
        if self.chat_status != 200 and not request.url.path.endswith(("speech-to-text", "text-to-speech", "text-to-speech/stream")):
            return httpx.Response(self.chat_status, json={"error": {"message": "no", "code": "x"}})
        return await super()._handle(request)

    def _choose(self, question):  # a believable mix: most ideas kept, some half, one missed
        text = question["instructions"]
        options = list(question["criteria"])
        want = self.labels.get("*") or ("recalled", "recalled", "partial", "absent", "recalled")[sum(map(ord, text)) % 5]
        self.labels = {**self.labels, text: want if want in options else options[0]}
        return super()._choose(question)

    def _say(self, body, calls, content=""):
        tools = {t["function"]["name"] for t in body.get("tools") or []}
        asked = body["messages"][0]["content"]
        if asked.startswith("A reader put a book down"):  # the question that calls them back, then the line that answers it
            content = json.dumps({"questions": [{"question": q} for q in WONDER]})
        elif asked.startswith("For each question, copy"):
            sent = body["messages"][1]["content"]
            line = " ".join(sent.split("<next_pages>")[1].split()[:14])
            content = json.dumps({"questions": [{"quote": line}] * len(re.findall(r"^\d+\. ", sent, re.MULTILINE))}, ensure_ascii=False)
        if "propose_ideas" in tools and not any(m["role"] == "tool" for m in body["messages"]):
            quotes = ["To act against one another, then, is contrary to nature"]
            if "captain" in str(body["messages"]):
                quotes = ["The old captain counted the lamps", "counted the lamps along the harbour wall", "wrote down every ship that failed to come home"]
            pages = [int(n) for n in re.findall(r"page number=\\*\"(\d+)", str(body["messages"]))]
            calls = tool_calls(("propose_ideas", {"ideas": [idea(q, min(pages, default=1), f"Something the page says, number {n}") for n, q in enumerate(quotes)]}))
        return super()._say(body, calls, content)


def fresh() -> Sarvam:
    fake = Sarvam({n: PAGE for n in range(1, 7)})
    fake.heard = {b"": SAID}
    fake.axo = lambda _: REPLIES[(len(fake.axo_requests) - 1) % 3]
    fake.doubt = lambda body: {"status": "answer", "answer": "Like a small lamp in a dark room, it helps you see one thing at a time. Here it means the work is shared.",
                               "quote": " ".join((re.search(r"stuck on:\n(.+)", body["messages"][1]["content"]) or re.search(r"<page[^>]*>\n(.+)", body["messages"][1]["content"]))[1].split()[:12])}
    fake.doubt_kinds = {"in the end": "ahead"}
    fake.recap = "Mini talked to everyone, and was afraid of the Cabuliwallah until he made her laugh."
    gateway._client = AsyncSarvamAI(api_subscription_key="test-key-not-real", httpx_client=httpx.AsyncClient(transport=httpx.MockTransport(fake._handle)))
    return fake


async def no_wait(_: float) -> None:
    pass


if not REAL:
    gateway._sleep = no_wait
    sarvam = fresh()
files: dict[str, bytes] = {}


async def store(data: bytes, suffix: str, content_type: str) -> str:
    files[path := f"tmp/{len(files)}-{id(data)}"] = data
    return path


async def fetch(path: str) -> bytes:
    return files[path]


async def discard(path: str) -> None:
    files.pop(path, None)


TALE = "The old captain counted the lamps along the harbour wall and wrote down every ship that failed to come home. "
FREE_BOOK = "<html><body><h2>INTRODUCTION</h2><p>" + "He drowns, says the critic. " * 20 + "</p>" + "".join(f"<h2>CHAPTER {n}.</h2>" + f"<p>{TALE * 8}</p>" * 6 for n in ("I", "II", "III")) + "</body></html>"
if not REAL:
    fetcher.new_client = lambda: httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(200, text=FREE_BOOK)))
uploads.store, uploads.fetch, uploads.discard, uploads.storage_configured = store, fetch, discard, lambda: True


@app.post("/__test/{what}")
async def control(what: str, request: Request) -> dict:
    """reset, sarvam {field: value}, cap {inr}, or later {days}: the reader comes back after that many days."""
    global sarvam
    body = json.loads(await request.body() or b"{}")
    if what in ("reset", "sarvam"):
        sarvam = fresh() if what == "reset" else sarvam
        for name, value in body.items():
            setattr(sarvam, name, value)
    if what in ("reset", "cap"):
        os.environ["DAILY_USER_CAP_INR"] = str(body.get("inr", 15))
        get_settings.cache_clear()
    if what == "later":
        async with transaction() as db:
            await db.execute("SET LOCAL session_replication_role = replica")  # the review log refuses edits, as it should; here time itself moves
            for table, column in await columns(db):
                await db.execute(f'UPDATE {table} SET {column} = {column} - make_interval(secs => %s)', (body["days"] * 86400,))
    return {"ok": True}


async def columns(db) -> list[tuple[str, str]]:
    """Every date of what the reader did. Sign-ins stay valid."""
    cur = await db.execute("""SELECT c.table_name, c.column_name FROM information_schema.columns c JOIN information_schema.tables t USING (table_schema, table_name)
        WHERE c.table_schema = 'public' AND t.table_type = 'BASE TABLE' AND c.data_type IN ('date', 'timestamp with time zone')
          AND c.table_name IN ('reading_sessions', 'idea_memory', 'review_events', 'ideas', 'day_plans', 'talks', 'talk_turns', 'doubts', 'doubt_pages', 'hooks', 'nudges', 'books')""")
    return [(r["table_name"], r["column_name"]) for r in await cur.fetchall()]


HEADERS = {h["key"]: h["value"] for h in json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))["headers"][0]["headers"]}
DIST = (ROOT / "frontend" / "dist").resolve()


@app.get("/{path:path}", include_in_schema=False)
async def web(path: str) -> Response:
    wanted = (DIST / path).resolve()
    found = path and wanted.is_relative_to(DIST) and wanted.is_file()
    return FileResponse(wanted if found else DIST / "index.html", headers=HEADERS)


if __name__ == "__main__":
    logging.basicConfig(format="%(name)s: %(message)s")
    for part in ("lumen", "curiosity"):
        logging.getLogger(f"cogni.{part}").setLevel("DEBUG" if REAL else "WARNING")
    migrate(server.get_uri())
    asyncio.run(uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=PORT, log_level=os.environ.get("E2E_LOG", "warning"))).serve(), loop_factory=asyncio.SelectorEventLoop)
