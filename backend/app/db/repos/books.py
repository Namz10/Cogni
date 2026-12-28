from __future__ import annotations

from typing import Any

from psycopg import AsyncConnection, sql

Conn = AsyncConnection[dict[str, Any]]
COLUMNS = """id, title, author, total_pages, book_lang, lens, hunt_question, status, created_at, library_slug,
  (SELECT max(s.page_to) FROM reading_sessions s WHERE s.book_id = books.id) AS last_page"""


async def create(conn: Conn, user_id: str, book_id: str, book: dict[str, Any]) -> dict[str, Any]:
    cur = await conn.execute(
        f"""INSERT INTO books (id, user_id, title, author, total_pages, book_lang, lens, hunt_question, library_slug, status)
            VALUES (%(id)s, %(user_id)s, %(title)s, %(author)s, %(total_pages)s, %(book_lang)s, %(lens)s, %(hunt_question)s, %(library_slug)s, %(status)s)
            RETURNING {COLUMNS}""", {"library_slug": None, "status": "reading", **book, "id": book_id, "user_id": user_id})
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


async def by_slug(conn: Conn, user_id: str, slug: str) -> dict[str, Any] | None:
    return await (await conn.execute(f"SELECT {COLUMNS} FROM books WHERE user_id = %s AND library_slug = %s", (user_id, slug))).fetchone()


async def library_pages(conn: Conn, user_id: str) -> list[dict[str, Any]]:
    """Which sittings of the library this reader has finished, by their last page."""
    return await (await conn.execute(
        """SELECT DISTINCT b.library_slug, s.page_to FROM books b JOIN reading_sessions s ON s.book_id = b.id
           WHERE b.user_id = %s AND b.library_slug IS NOT NULL""", (user_id,))).fetchall()
