"""The 90-second sample. Its two pages were read and checked by the real pipeline (scripts/make_demo.py) and saved here.

Nothing after that is recorded: transcription and verdicts run live.
"""

from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.clock import utcnow
from app.db.repos import books, capture, reading
from app.domain.streak import local_day
from app.services.auth import new_id

SEED = Path(__file__).resolve().parents[1] / "demo" / "meditations.json"


@lru_cache
def seed() -> dict[str, Any]:
    return dict(json.loads(SEED.read_text(encoding="utf-8")))


async def fill(conn: capture.Conn, user: dict[str, Any]) -> None:
    data = seed()
    book = await books.create(conn, user["id"], new_id(), {**data["book"], "total_pages": None, "book_lang": "en-IN", "lens": "absorb", "hunt_question": None})
    today: date = local_day(utcnow(), user["tz"], user["day_cutoff_hours"])
    first, last = data["pages"]
    session = await reading.create(conn, user["id"], {
        "id": new_id(), "book_id": book["id"], "client_request_id": "sample", "page_from": first, "page_to": last, "pages_counted": last - first + 1,
        "is_reread": False, "lens": "absorb", "hunt_question": None, "local_day": today, "state": "retelling", "floor_pages": user["floor_pages"], "checking": True})
    await capture.add_ideas(conn, user["id"], book["id"], session["id"], [{**i, "id": new_id()} for i in data["ideas"]])
    await capture.add_traces(conn, session["id"], [(a, n, t, s) for a, n, t, s in data["trace"]])
    await capture.update_session(conn, user["id"], session["id"], 0, verified_pages=last - first + 1, keyterms=data["keyterms"], rejected_count=data["rejected_count"])
