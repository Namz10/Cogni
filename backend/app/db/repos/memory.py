"""Review events (the log) and idea_memory (a cache rebuilt from it)."""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from psycopg import AsyncConnection
from psycopg.types.json import Jsonb

from app.domain.scheduler import Event, Mode, replay

Conn = AsyncConnection[dict[str, Any]]


async def due(conn: Conn, user_id: str, now: datetime) -> list[dict[str, Any]]:
    return await (await conn.execute(
        """SELECT i.id AS idea_id, i.book_id, i.importance, i.cue, m.card_json, m.due_at
           FROM ideas i JOIN idea_memory m ON m.idea_id = i.id
           WHERE i.user_id = %s AND i.in_queue AND i.deleted_at IS NULL AND m.due_at <= %s""", (user_id, now))).fetchall()


async def add_event(conn: Conn, idea_id: str, verdict: str, rating: int | None, key: str, *, at: datetime, session_id: str | None = None,
                    previous: str | None = None, probabilities: dict[str, float] | None = None, threshold: float | None = None,
                    cued: bool = False, model: str | None = None, note: str | None = None) -> str:
    event_id = uuid.uuid4().hex
    await conn.execute(
        """INSERT INTO review_events (id, idea_id, session_id, previous_event_id, verdict, probabilities, cued, rating, model, threshold, override_note, created_at, idempotency_key)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (event_id, idea_id, session_id, previous, verdict, Jsonb(probabilities) if probabilities else None, cued, rating, model, threshold, note, at, key))
    return event_id


async def last_event(conn: Conn, idea_id: str, session_id: str) -> str | None:
    row = await (await conn.execute(
        "SELECT id FROM review_events WHERE idea_id = %s AND session_id = %s ORDER BY created_at DESC, id DESC LIMIT 1", (idea_id, session_id))).fetchone()
    return row["id"] if row else None


async def rebuild(conn: Conn, user_id: str, mode: Mode, only: Sequence[str] | None = None) -> int:
    """Recompute scheduled ideas from their events. Safe to repeat: the log is the truth."""
    ideas = await (await conn.execute(
        """SELECT i.id, i.created_at FROM ideas i
           WHERE i.user_id = %(user)s AND (%(only)s::text[] IS NULL OR i.id = ANY(%(only)s))
             AND (i.in_queue OR EXISTS (SELECT 1 FROM review_events e WHERE e.idea_id = i.id))""", {"user": user_id, "only": only if only is None else list(only)})).fetchall()
    if not ideas:
        return 0
    events: dict[str, list[Event]] = defaultdict(list)
    for e in await (await conn.execute(
            """SELECT e.id, e.idea_id, e.created_at, e.rating, e.session_id, e.previous_event_id
               FROM review_events e JOIN ideas i ON i.id = e.idea_id WHERE i.user_id = %s AND i.id = ANY(%s)""", (user_id, [i["id"] for i in ideas]))).fetchall():
        events[e["idea_id"]].append(Event(e["id"], e["created_at"], e["rating"], e["session_id"], e["previous_event_id"]))
    rows = []
    for idea in ideas:
        m = replay(events[idea["id"]], idea["created_at"], mode)
        rows.append((idea["id"], Jsonb(m.card), m.ladder_step, m.due_at))
    async with conn.cursor() as cur:
        await cur.executemany(
            """INSERT INTO idea_memory (idea_id, card_json, ladder_step, due_at) VALUES (%s, %s, %s, %s)
               ON CONFLICT (idea_id) DO UPDATE SET card_json = EXCLUDED.card_json, ladder_step = EXCLUDED.ladder_step,
                 due_at = EXCLUDED.due_at, version = idea_memory.version + 1""", rows)
    return len(rows)
