"""Kept ideas: the Vault, reviews and export."""

from __future__ import annotations

from typing import Any

from psycopg import AsyncConnection, sql

from app.db.repos.memory import SHOWN

Conn = AsyncConnection[dict[str, Any]]
_IDEA = f"""i.id, i.book_id, b.title AS book_title, i.text, i.text_local, i.quote, i.page_no, i.origin, i.importance, i.in_queue, i.cue, i.created_at,
  s.local_day, m.due_at,
  (SELECT count(*) FROM review_events e WHERE e.idea_id = i.id AND e.session_id IS NULL)::int AS reviews,
  (SELECT e.verdict FROM review_events e WHERE e.idea_id = i.id ORDER BY e.created_at DESC, e.id DESC LIMIT 1) AS last_label,
  (SELECT max(e.created_at) FROM review_events e WHERE e.idea_id = i.id) AS last_seen_at
  FROM ideas i JOIN books b ON b.id = i.book_id JOIN reading_sessions s ON s.id = i.session_id LEFT JOIN idea_memory m ON m.idea_id = i.id
  WHERE i.user_id = %s AND i.deleted_at IS NULL
    AND {SHOWN}"""


async def ideas(conn: Conn, user_id: str) -> list[dict[str, Any]]:
    return await (await conn.execute(f"SELECT {_IDEA} ORDER BY i.created_at DESC, i.id LIMIT 2000", (user_id,))).fetchall()


async def idea(conn: Conn, user_id: str, idea_id: str) -> dict[str, Any] | None:
    return await (await conn.execute(f"SELECT {_IDEA} AND i.id = %s FOR UPDATE OF i", (user_id, idea_id))).fetchone()


async def change(conn: Conn, user_id: str, idea_id: str, changes: dict[str, Any]) -> None:
    query = sql.SQL("UPDATE ideas SET {} WHERE user_id = %s AND id = %s").format(
        sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(k)) for k in changes))
    await conn.execute(query, (*changes.values(), user_id, idea_id))


async def delete(conn: Conn, user_id: str, idea_id: str) -> bool:
    cur = await conn.execute("UPDATE ideas SET deleted_at = now(), in_queue = FALSE WHERE user_id = %s AND id = %s AND deleted_at IS NULL", (user_id, idea_id))
    return cur.rowcount == 1


async def event_by_key(conn: Conn, user_id: str, key: str) -> dict[str, Any] | None:
    return await (await conn.execute(
        "SELECT e.id, e.verdict, e.idea_id, e.model FROM review_events e JOIN ideas i ON i.id = e.idea_id WHERE i.user_id = %s AND e.idempotency_key = %s", (user_id, key))).fetchone()


async def sealed_sessions(conn: Conn, user_id: str) -> list[dict[str, Any]]:
    return await (await conn.execute(
        """SELECT s.id, s.book_id, b.title AS book_title, b.author, s.page_from, s.page_to, s.local_day, s.takeaway, s.action_line, s.action_done, s.open_question,
                  (SELECT u.text FROM utterances u WHERE u.session_id = s.id AND u.seq = 0 AND u.role = 'reader') AS retelling
           FROM reading_sessions s JOIN books b ON b.id = s.book_id WHERE s.user_id = %s AND s.state = 'sealed' ORDER BY b.title, b.id, s.sealed_at""", (user_id,))).fetchall()


async def stored_files(conn: Conn, user_id: str, book_id: str | None = None) -> list[str]:
    return [r["path"] for r in await (await conn.execute(
        """SELECT DISTINCT p.path FROM page_assets p JOIN reading_sessions s ON s.id = p.session_id
           WHERE p.user_id = %s AND p.path IS NOT NULL AND (%s::text IS NULL OR s.book_id = %s)""", (user_id, book_id, book_id))).fetchall()]


async def delete_user(conn: Conn, user_id: str) -> None:
    await conn.execute("DELETE FROM users WHERE id = %s", (user_id,))  # everything else cascades
