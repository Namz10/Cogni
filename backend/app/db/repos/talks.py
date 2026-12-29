"""Conversations with Axo. Every query is limited to one reader, and touches nothing of the memory check."""

from __future__ import annotations

from typing import Any

from psycopg import AsyncConnection

Conn = AsyncConnection[dict[str, Any]]


async def start(conn: Conn, user_id: str, talk_id: str, title: str, book_id: str | None) -> dict[str, Any]:
    """A new talk. One that was opened about this book and never used is taken up again."""
    unused = await (await conn.execute(
        """UPDATE talks t SET updated_at = now() WHERE t.id = (
             SELECT id FROM talks WHERE user_id = %s AND title = %s AND book_id IS NOT DISTINCT FROM %s
               AND NOT EXISTS (SELECT 1 FROM talk_turns WHERE talk_id = talks.id) LIMIT 1)
           RETURNING id, title, book_id, updated_at""", (user_id, title, book_id))).fetchone()
    if unused:
        return unused
    row = await (await conn.execute(
        "INSERT INTO talks (id, user_id, title, book_id) VALUES (%s, %s, %s, %s) RETURNING id, title, book_id, updated_at",
        (talk_id, user_id, title, book_id))).fetchone()
    assert row is not None
    return row


async def list_all(conn: Conn, user_id: str) -> list[dict[str, Any]]:
    """Talks where something was said, newest first, each with the last thing the reader said."""
    return await (await conn.execute(
        """SELECT t.id, t.title, t.book_id, t.updated_at, last.n + 1 AS turns, last.text AS last_said
           FROM talks t JOIN LATERAL (SELECT n, text FROM talk_turns WHERE talk_id = t.id AND who = 'reader' ORDER BY n DESC LIMIT 1) last ON TRUE
           WHERE t.user_id = %s ORDER BY t.updated_at DESC, t.id LIMIT 50""", (user_id,))).fetchall()


async def get(conn: Conn, user_id: str, talk_id: str) -> dict[str, Any] | None:
    return await (await conn.execute("SELECT id, title, book_id, updated_at FROM talks WHERE user_id = %s AND id = %s", (user_id, talk_id))).fetchone()


async def forget(conn: Conn, user_id: str, talk_id: str) -> bool:
    return (await conn.execute("DELETE FROM talks WHERE user_id = %s AND id = %s", (user_id, talk_id))).rowcount == 1


async def turns(conn: Conn, user_id: str, talk_id: str) -> list[dict[str, Any]]:
    return await (await conn.execute(
        """SELECT said.n, said.text AS said, axo.text AS reply
           FROM talk_turns said JOIN talks t ON t.id = said.talk_id LEFT JOIN talk_turns axo ON axo.talk_id = said.talk_id AND axo.n = said.n AND axo.who = 'axo'
           WHERE t.user_id = %s AND t.id = %s AND said.who = 'reader' ORDER BY said.n""", (user_id, talk_id))).fetchall()


async def say(conn: Conn, talk_id: str, n: int, text: str) -> None:
    """Keep the reader's words. Until Axo has answered, sending the turn again may change them."""
    await conn.execute(
        """INSERT INTO talk_turns (talk_id, n, who, text) VALUES (%s, %s, 'reader', %s)
           ON CONFLICT (talk_id, n, who) DO UPDATE SET text = EXCLUDED.text""", (talk_id, n, text))
    await conn.execute("UPDATE talks SET updated_at = now() WHERE id = %s", (talk_id,))


async def answer(conn: Conn, talk_id: str, n: int, text: str) -> str:
    """Keep Axo's reply. If the same turn was answered twice at once, the first reply is the one that counts."""
    await conn.execute("INSERT INTO talk_turns (talk_id, n, who, text) VALUES (%s, %s, 'axo', %s) ON CONFLICT DO NOTHING", (talk_id, n, text))
    row = await (await conn.execute("SELECT text FROM talk_turns WHERE talk_id = %s AND n = %s AND who = 'axo'", (talk_id, n))).fetchone()
    assert row is not None
    return str(row["text"])
