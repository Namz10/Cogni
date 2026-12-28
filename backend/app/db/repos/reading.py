from __future__ import annotations

from datetime import date
from typing import Any

from psycopg import AsyncConnection

Conn = AsyncConnection[dict[str, Any]]
_STATE = "CASE WHEN state = 'probing' THEN 'sealing' ELSE state END AS state"  # an old step, see capture.py
# How far a check really is, which the state alone doesn't say: someone may talk while their pages are still being read, or type without any pages.
_STEP = """(SELECT b.title FROM books b WHERE b.id = s.book_id) AS book_title,
  CASE WHEN state NOT IN ('sealing', 'probing') THEN CASE WHEN retold_at IS NULL THEN 'tell' ELSE 'told' END
       WHEN EXISTS (SELECT 1 FROM verdicts v WHERE v.session_id = s.id) THEN 'results' ELSE 'kept' END AS step, version > 0 AS declined"""
COLUMNS = f"id, book_id, {_STATE}, page_from, page_to, pages_counted, verified_pages, is_reread, lens, hunt_question, local_day, version, created_at"


async def create(conn: Conn, user_id: str, session: dict[str, Any]) -> dict[str, Any]:
    cur = await conn.execute(
        f"""INSERT INTO reading_sessions (id, user_id, book_id, client_request_id, page_from, page_to, pages_counted, is_reread,
                                          lens, hunt_question, local_day, state, checking, floor_pages)
            VALUES (%(id)s, %(user_id)s, %(book_id)s, %(client_request_id)s, %(page_from)s, %(page_to)s, %(pages_counted)s,
                    %(is_reread)s, %(lens)s, %(hunt_question)s, %(local_day)s, %(state)s, %(checking)s, %(floor_pages)s)
            RETURNING {COLUMNS}""", {**session, "user_id": user_id})
    row = await cur.fetchone()
    assert row is not None
    return row


async def by_request_id(conn: Conn, user_id: str, request_id: str) -> dict[str, Any] | None:
    return await (await conn.execute(
        f"SELECT {COLUMNS} FROM reading_sessions WHERE user_id = %s AND client_request_id = %s", (user_id, request_id))).fetchone()


async def get(conn: Conn, user_id: str, session_id: str) -> dict[str, Any] | None:
    return await (await conn.execute(f"SELECT {COLUMNS} FROM reading_sessions WHERE user_id = %s AND id = %s", (user_id, session_id))).fetchone()


async def ranges(conn: Conn, user_id: str, book_id: str) -> list[dict[str, Any]]:
    return await (await conn.execute(
        "SELECT page_from, page_to, local_day FROM reading_sessions WHERE user_id = %s AND book_id = %s", (user_id, book_id))).fetchall()


async def history(conn: Conn, user_id: str) -> list[dict[str, Any]]:
    return await (await conn.execute(
        """SELECT id, book_id, local_day, created_at, pages_counted, CASE WHEN action_done IS NULL THEN action_line END AS action_line, floor_pages
           FROM reading_sessions WHERE user_id = %s ORDER BY created_at, id""", (user_id,))).fetchall()


async def remove(conn: Conn, user_id: str, session_id: str) -> None:
    await conn.execute("DELETE FROM reading_sessions WHERE user_id = %s AND id = %s", (user_id, session_id))


async def set_action_done(conn: Conn, user_id: str, session_id: str, done: bool) -> bool:
    return (await conn.execute("UPDATE reading_sessions SET action_done = %s WHERE user_id = %s AND id = %s AND action_line IS NOT NULL", (done, user_id, session_id))).rowcount == 1


async def whole_book(conn: Conn, user_id: str, book_id: str) -> dict[str, Any] | None:
    """What this reading of a book came to: how many days it took, since when, and how many of its ideas they remembered."""
    return await (await conn.execute(
        """SELECT count(DISTINCT s.local_day)::int AS days, min(s.local_day) AS since,
                  (SELECT count(DISTINCT v.idea_id)::int FROM verdicts v JOIN ideas i ON i.id = v.idea_id
                   WHERE i.user_id = b.user_id AND i.book_id = b.id AND i.deleted_at IS NULL AND v.is_current AND v.label IN ('recalled', 'partial', 'recalled_after_cue')) AS ideas
           FROM reading_sessions s JOIN books b ON b.id = s.book_id
           WHERE s.user_id = %s AND s.book_id = %s AND (b.begun_at IS NULL OR s.created_at >= b.begun_at) GROUP BY b.id""", (user_id, book_id))).fetchone()


async def set_floor(conn: Conn, user_id: str, local_day: date, floor_pages: int) -> None:
    """A new minimum holds from today on. The days before keep the one they were read under."""
    await conn.execute("UPDATE reading_sessions SET floor_pages = %s WHERE user_id = %s AND local_day = %s", (floor_pages, user_id, local_day))


async def latest_open(conn: Conn, user_id: str, local_day: date) -> dict[str, Any] | None:
    """The unfinished check of today, or of this week if they haven't read on since. A reading nobody wanted checked isn't waiting for anything."""
    return await (await conn.execute(
        f"""SELECT id, book_id, page_from, page_to, local_day, {_STATE}, {_STEP} FROM reading_sessions s
            WHERE user_id = %s AND state <> 'sealed' AND checking AND (local_day = %s OR (created_at > now() - INTERVAL '7 days'
              AND NOT EXISTS (SELECT 1 FROM reading_sessions x WHERE x.user_id = s.user_id AND x.created_at > s.created_at)))
            ORDER BY created_at DESC LIMIT 1""", (user_id, local_day))).fetchone()


async def last_unchecked(conn: Conn, user_id: str) -> dict[str, Any] | None:
    """The latest reading, if it was this week and isn't being checked. For someone who read on first and wants the check after all.
    Nothing but opening a check raises its version, so one above 0 was opened and then skipped: `declined`."""
    row = await (await conn.execute(
        f"""SELECT id, book_id, page_from, page_to, local_day, {_STATE}, {_STEP}, checking, created_at > now() - INTERVAL '7 days' AS fresh FROM reading_sessions s
            WHERE user_id = %s ORDER BY created_at DESC, id LIMIT 1""", (user_id,))).fetchone()
    return row if row and row["fresh"] and not row["checking"] and row["state"] != "sealed" else None
