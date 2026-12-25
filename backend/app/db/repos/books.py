from __future__ import annotations

from typing import Any

from psycopg import AsyncConnection, sql

Conn = AsyncConnection[dict[str, Any]]
COLUMNS = "id, title, author, total_pages, book_lang, lens, hunt_question, status, created_at"


async def create(conn: Conn, user_id: str, book_id: str, book: dict[str, Any]) -> dict[str, Any]:
    cur = await conn.execute(
        f"""INSERT INTO books (id, user_id, title, author, total_pages, book_lang, lens, hunt_question)
            VALUES (%(id)s, %(user_id)s, %(title)s, %(author)s, %(total_pages)s, %(book_lang)s, %(lens)s, %(hunt_question)s)
            RETURNING {COLUMNS}""", {**book, "id": book_id, "user_id": user_id})
    row = await cur.fetchone()
    assert row is not None
    return row


async def list_all(conn: Conn, user_id: str) -> list[dict[str, Any]]:
    return await (await conn.execute(f"SELECT {COLUMNS} FROM books WHERE user_id = %s ORDER BY created_at DESC, id", (user_id,))).fetchall()


async def get(conn: Conn, user_id: str, book_id: str) -> dict[str, Any] | None:
    return await (await conn.execute(f"SELECT {COLUMNS} FROM books WHERE user_id = %s AND id = %s", (user_id, book_id))).fetchone()


async def update(conn: Conn, user_id: str, book_id: str, changes: dict[str, Any]) -> dict[str, Any] | None:
    query = sql.SQL("UPDATE books SET {} WHERE user_id = %s AND id = %s RETURNING {}").format(
        sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(k)) for k in changes), sql.SQL(COLUMNS))
    return await (await conn.execute(query, (*changes.values(), user_id, book_id))).fetchone()
