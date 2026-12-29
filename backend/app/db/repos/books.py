from __future__ import annotations

from typing import Any

from psycopg import AsyncConnection, sql

Conn = AsyncConnection[dict[str, Any]]
COLUMNS = """id, title, author, total_pages, book_lang, lens, hunt_question, status, created_at, library_slug,
  (SELECT max(s.page_to) FROM reading_sessions s WHERE s.book_id = books.id AND (books.begun_at IS NULL OR s.created_at >= books.begun_at)) AS last_page"""
# last_page is the one place that says how far a reader is: the furthest page of this reading of the book, however often they go back.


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


async def remove(conn: Conn, user_id: str, book_id: str) -> bool:
    return (await conn.execute("DELETE FROM books WHERE user_id = %s AND id = %s", (user_id, book_id))).rowcount == 1  # its readings, ideas and questions go with it


async def begin_again(conn: Conn, user_id: str, book_id: str, session_id: str) -> None:
    """They had finished it, and this reading is the first of the next time. The questions of the last time were asked, and most of them are answered."""
    await conn.execute("UPDATE books SET begun_at = (SELECT created_at FROM reading_sessions WHERE user_id = %s AND id = %s) WHERE user_id = %s AND id = %s", (user_id, session_id, user_id, book_id))
    await conn.execute("DELETE FROM hooks WHERE user_id = %s AND book_id = %s", (user_id, book_id))


async def by_slug(conn: Conn, user_id: str, slug: str) -> dict[str, Any] | None:
    return await (await conn.execute(f"SELECT {COLUMNS} FROM books WHERE user_id = %s AND library_slug = %s", (user_id, slug))).fetchone()


async def library_pages(conn: Conn, user_id: str) -> list[dict[str, Any]]:
    """Which sittings of the library this reader has finished, by their last page."""
    return await (await conn.execute(
        """SELECT DISTINCT b.library_slug, s.page_to FROM books b JOIN reading_sessions s ON s.book_id = b.id
           WHERE b.user_id = %s AND b.library_slug IS NOT NULL""", (user_id,))).fetchall()
