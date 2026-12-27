from __future__ import annotations

from datetime import date
from typing import Any

from psycopg import AsyncConnection

Conn = AsyncConnection[dict[str, Any]]
_STATE = "CASE WHEN state = 'probing' THEN 'sealing' ELSE state END AS state"  # an old step, see capture.py
COLUMNS = f"id, book_id, {_STATE}, page_from, page_to, pages_counted, verified_pages, is_reread, lens, hunt_question, local_day, version, created_at"


async def create(conn: Conn, user_id: str, session: dict[str, Any]) -> dict[str, Any]:
    cur = await conn.execute(
        f"""INSERT INTO reading_sessions (id, user_id, book_id, client_request_id, page_from, page_to, pages_counted, is_reread,
                                          lens, hunt_question, local_day, state)
            VALUES (%(id)s, %(user_id)s, %(book_id)s, %(client_request_id)s, %(page_from)s, %(page_to)s, %(pages_counted)s,
                    %(is_reread)s, %(lens)s, %(hunt_question)s, %(local_day)s, %(state)s)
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
        """SELECT id, book_id, local_day, created_at, page_to, pages_counted, action_line
           FROM reading_sessions WHERE user_id = %s ORDER BY created_at, id""", (user_id,))).fetchall()


async def latest_open(conn: Conn, user_id: str, local_day: date) -> dict[str, Any] | None:
    """Today's unfinished session, so a closed tab can pick it up again."""
    return await (await conn.execute(
        f"""SELECT id, book_id, page_from, page_to, {_STATE} FROM reading_sessions
           WHERE user_id = %s AND local_day = %s AND state <> 'sealed' ORDER BY created_at DESC LIMIT 1""", (user_id, local_day))).fetchone()
