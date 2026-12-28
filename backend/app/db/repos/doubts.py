"""Doubts, the pages added for them, and what is searched to answer them. Reads nothing the memory check found out about the reader."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from psycopg import AsyncConnection

Conn = AsyncConnection[dict[str, Any]]
_DOUBT = "id, book_id, kind, question, answer, found, quote, page_no, sitting, spot, created_at"


async def add(conn: Conn, user_id: str, doubt: dict[str, Any]) -> dict[str, Any]:
    row = await (await conn.execute(
        f"""INSERT INTO doubts (id, user_id, book_id, kind, question, answer, found, quote, page_no, sitting, spot)
            VALUES (%(id)s, %(user_id)s, %(book_id)s, %(kind)s, %(question)s, %(answer)s, %(found)s, %(quote)s, %(page_no)s, %(sitting)s, %(spot)s) RETURNING {_DOUBT}""",
        {**doubt, "user_id": user_id})).fetchone()
    assert row is not None
    return row


async def get(conn: Conn, user_id: str, doubt_id: str) -> dict[str, Any] | None:
    return await (await conn.execute(f"SELECT {_DOUBT} FROM doubts WHERE user_id = %s AND id = %s", (user_id, doubt_id))).fetchone()


async def of_book(conn: Conn, user_id: str, book_id: str) -> list[dict[str, Any]]:
    """The ones that were answered. A fixed reply is no use later."""
    return await (await conn.execute(
        f"SELECT {_DOUBT} FROM doubts WHERE user_id = %s AND book_id = %s AND found ORDER BY created_at DESC, id LIMIT 30", (user_id, book_id))).fetchall()


async def forget(conn: Conn, user_id: str, doubt_id: str) -> bool:
    return (await conn.execute("DELETE FROM doubts WHERE user_id = %s AND id = %s", (user_id, doubt_id))).rowcount == 1


async def pages(conn: Conn, user_id: str, book_id: str) -> list[dict[str, Any]]:
    return await (await conn.execute(
        """SELECT id, page_no, sha256, position, remote_job_id, status, page_text, EXTRACT(EPOCH FROM now() - created_at)::float8 AS age_seconds
           FROM doubt_pages WHERE user_id = %s AND book_id = %s AND purge_after > now() ORDER BY page_no, created_at""", (user_id, book_id))).fetchall()


async def pages_for_a_check(conn: Conn, user_id: str, book_id: str) -> list[dict[str, Any]]:
    """Text of pages already read for a memory check. The text only: never what the check made of them."""
    return await (await conn.execute(
        """SELECT p.page_no, p.ocr_text AS page_text FROM page_assets p JOIN reading_sessions s ON s.id = p.session_id
           WHERE p.user_id = %s AND s.book_id = %s AND p.status = 'parsed' AND p.purge_after > now() ORDER BY p.page_no""", (user_id, book_id))).fetchall()


async def add_pages(conn: Conn, user_id: str, book_id: str, rows: Sequence[dict[str, Any]]) -> None:
    """A page sent again replaces the earlier photo of it."""
    await conn.execute("DELETE FROM doubt_pages WHERE user_id = %s AND book_id = %s AND page_no = ANY(%s)", (user_id, book_id, [r["page_no"] for r in rows]))
    async with conn.cursor() as cur:
        await cur.executemany(
            """INSERT INTO doubt_pages (id, user_id, book_id, page_no, sha256, position, remote_job_id, status, page_text)
               VALUES (%(id)s, %(user_id)s, %(book_id)s, %(page_no)s, %(sha256)s, %(position)s, %(remote_job_id)s, %(status)s, %(page_text)s)""",
            [{**r, "user_id": user_id, "book_id": book_id} for r in rows])


async def set_page(conn: Conn, user_id: str, page_id: str, text: str | None) -> None:
    await conn.execute("UPDATE doubt_pages SET status = %s, page_text = %s WHERE user_id = %s AND id = %s", ("ready" if text else "failed", text, user_id, page_id))


async def purge(conn: Conn) -> None:
    await conn.execute("DELETE FROM doubt_pages WHERE purge_after < now()")


async def vectors(conn: Conn, slug: str, numbers: Sequence[int]) -> dict[int, bytes]:
    rows = await (await conn.execute("SELECT n, vectors FROM part_vectors WHERE slug = %s AND n = ANY(%s)", (slug, list(numbers)))).fetchall()
    return {r["n"]: r["vectors"] for r in rows}


async def keep_vectors(conn: Conn, slug: str, found: dict[int, bytes]) -> None:
    async with conn.cursor() as cur:
        await cur.executemany("INSERT INTO part_vectors (slug, n, vectors) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING", [(slug, n, v) for n, v in found.items()])


async def named_later(conn: Conn, slug: str, read: Sequence[int], names: Sequence[str]) -> bool:
    """Whether any of these names is in a part the reader hasn't opened, and isn't just an ordinary word with a capital."""
    row = await (await conn.execute(
        r"""SELECT EXISTS (SELECT 1 FROM unnest(%s::text[]) AS name
              WHERE EXISTS (SELECT 1 FROM work_parts WHERE slug = %s AND n <> ALL(%s) AND pages::text ~ ('\m' || name || '\M'))
                AND NOT EXISTS (SELECT 1 FROM work_parts WHERE slug = %s AND pages::text ~ ('\m' || lower(name) || '\M'))) AS found""",
        (list(names), slug, list(read), slug))).fetchone()
    return bool(row and row["found"])
