"""The question that waits at a place in a book, and what it is written from. Every query is limited to one reader."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from psycopg import AsyncConnection
from psycopg.types.json import Jsonb

Conn = AsyncConnection[dict[str, Any]]
_MINE = "user_id = %s AND book_id = %s AND after_page = %s"


async def get(conn: Conn, user_id: str, book_id: str, after_page: int) -> dict[str, Any] | None:
    return await (await conn.execute(f"SELECT picks, context, made, at, shown_at, guess, COALESCE(lease_until > now(), FALSE) AS writing FROM hooks WHERE {_MINE}", (user_id, book_id, after_page))).fetchone()


async def asked_before(conn: Conn, user_id: str, book_id: str, page: int) -> list[dict[str, Any]]:
    """The questions this reader was really shown before this page, the latest first."""
    return await (await conn.execute(
        "SELECT after_page, picks, at, guess FROM hooks WHERE user_id = %s AND book_id = %s AND after_page < %s AND shown_at IS NOT NULL ORDER BY after_page DESC",
        (user_id, book_id, page))).fetchall()


async def lease(conn: Conn, user_id: str, book_id: str, after_page: int, context: str, seconds: int, most: int) -> bool:
    """Take the writing of this question, unless it is being written, was written from the same things, or has been seen already."""
    row = await (await conn.execute(
        """INSERT INTO hooks AS h (user_id, book_id, after_page, made, lease_until) VALUES (%s, %s, %s, 1, now() + %s)
           ON CONFLICT (user_id, book_id, after_page) DO UPDATE SET made = h.made + 1, lease_until = EXCLUDED.lease_until
             WHERE h.context IS DISTINCT FROM %s AND h.shown_at IS NULL AND h.at = 0 AND h.made < %s AND (h.lease_until IS NULL OR h.lease_until < now())
           RETURNING 1 AS ok""", (user_id, book_id, after_page, timedelta(seconds=seconds), context, most))).fetchone()
    return row is not None


async def save(conn: Conn, user_id: str, book_id: str, after_page: int, context: str | None, picks: list[dict[str, Any]], *, count_it: bool = True) -> None:
    """Without a context the lease is only given back, and what was there stays. A try that failed for reasons of its own isn't counted."""
    await conn.execute(
        f"""UPDATE hooks SET lease_until = NULL, made = made - %s, context = COALESCE(%s, context),
              picks = CASE WHEN %s::text IS NULL OR shown_at IS NOT NULL THEN picks ELSE %s END WHERE {_MINE}""",
        (0 if count_it else 1, context, context, Jsonb(picks), user_id, book_id, after_page))


async def ask(conn: Conn, user_id: str, book_id: str, after_page: int, at: int, *, seen: bool) -> bool:
    """This is the one being asked now. `seen` when the app itself showed it. A guess belongs to the question it was made for."""
    cur = await conn.execute(
        f"UPDATE hooks SET at = %s, shown_at = CASE WHEN %s THEN now() END, guess = CASE WHEN at = %s THEN guess END WHERE {_MINE} AND %s < jsonb_array_length(picks)",
        (at, seen, at, user_id, book_id, after_page, at))
    return cur.rowcount == 1


async def guess(conn: Conn, user_id: str, book_id: str, after_page: int, text: str) -> bool:
    return (await conn.execute(f"UPDATE hooks SET guess = %s WHERE {_MINE}", (text, user_id, book_id, after_page))).rowcount == 1


async def last_reading(conn: Conn, user_id: str, book_id: str) -> dict[str, Any] | None:
    """The latest reading, with what they said about it if they checked it, and the page they have got to (books.last_page)."""
    return await (await conn.execute(
        """SELECT s.id, s.open_question, s.created_at,
                  (SELECT max(x.page_to) FROM reading_sessions x WHERE x.book_id = b.id AND (b.begun_at IS NULL OR x.created_at >= b.begun_at)) AS last_page,
                  (SELECT u.text FROM utterances u WHERE u.session_id = s.id AND u.seq = 0 AND u.role = 'reader') AS retelling
           FROM reading_sessions s JOIN books b ON b.id = s.book_id WHERE s.user_id = %s AND s.book_id = %s ORDER BY s.created_at DESC, s.id LIMIT 1""", (user_id, book_id))).fetchone()


async def checked_ideas(conn: Conn, user_id: str, book_id: str, limit: int) -> list[dict[str, Any]]:
    """Ideas from the latest pages whose check is over, so asking about them can't spoil one."""
    return await (await conn.execute(
        """SELECT i.text, i.quote, i.page_no FROM ideas i JOIN reading_sessions s ON s.id = i.session_id
           WHERE i.user_id = %s AND i.book_id = %s AND i.origin = 'page' AND i.deleted_at IS NULL AND s.state = 'sealed'
           ORDER BY i.page_no DESC, i.importance DESC, i.id LIMIT %s""", (user_id, book_id, limit))).fetchall()


async def asked_lumen(conn: Conn, user_id: str, book_id: str, limit: int) -> list[str]:
    rows = await (await conn.execute("SELECT question FROM doubts WHERE user_id = %s AND book_id = %s ORDER BY created_at DESC, id LIMIT %s", (user_id, book_id, limit))).fetchall()
    return [r["question"] for r in rows]


async def told_axo(conn: Conn, user_id: str, book_id: str, limit: int) -> list[str]:
    """What the reader said, never what Axo said: Axo hasn't read the book."""
    rows = await (await conn.execute(
        """SELECT u.text FROM talk_turns u JOIN talks t ON t.id = u.talk_id WHERE t.user_id = %s AND t.book_id = %s AND u.who = 'reader'
           ORDER BY u.created_at DESC, u.n DESC LIMIT %s""", (user_id, book_id, limit))).fetchall()
    return [r["text"] for r in rows]
