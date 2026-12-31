"""Books fetched for readers. A work belongs to nobody, so these queries take no user."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from typing import Any

from psycopg import AsyncConnection
from psycopg.types.json import Jsonb

from app.domain.bookcut import Part

Conn = AsyncConnection[dict[str, Any]]


async def get(conn: Conn, slug: str) -> dict[str, Any] | None:
    return await (await conn.execute("SELECT slug, title, author, lang, lens, source_url, sittings, words FROM works WHERE slug = %s", (slug,))).fetchone()


async def many(conn: Conn, slugs: Sequence[str]) -> list[dict[str, Any]]:
    return await (await conn.execute("SELECT slug, title, author, lang, lens, sittings, words FROM works WHERE slug = ANY(%s)", (list(slugs),))).fetchall()


async def add(conn: Conn, work: dict[str, Any], parts: Sequence[Part]) -> None:
    """Two readers may ask for the same new book at once. The first copy stays."""
    made = await conn.execute(
        """INSERT INTO works (slug, title, author, lang, lens, source_url, sittings, words)
           VALUES (%(slug)s, %(title)s, %(author)s, %(lang)s, %(lens)s, %(source_url)s, %(sittings)s, %(words)s) ON CONFLICT DO NOTHING""",
        {**work, "sittings": len(parts), "words": sum(p.words for p in parts)})
    if made.rowcount != 1:
        return
    async with conn.cursor() as cur, cur.copy("COPY work_parts (slug, n, chapter, chapter_part, chapter_parts, pages, words) FROM STDIN") as copy:
        for n, p in enumerate(parts, 1):
            await copy.write_row((work["slug"], n, p.chapter, p.chapter_part, p.chapter_parts, Jsonb(p.pages), p.words))


async def part(conn: Conn, slug: str, n: int) -> dict[str, Any] | None:
    return await (await conn.execute(
        "SELECT n, chapter, chapter_part, chapter_parts, pages, words, prepared, attempts FROM work_parts WHERE slug = %s AND n = %s", (slug, n))).fetchone()


async def chapters(conn: Conn, slug: str) -> list[dict[str, Any]]:
    """Where each chapter starts."""
    return await (await conn.execute("SELECT chapter AS name, n AS sitting FROM work_parts WHERE slug = %s AND chapter_part = 1 AND chapter IS NOT NULL ORDER BY n", (slug,))).fetchall()


async def pages_up_to(conn: Conn, slug: str, numbers: Sequence[int]) -> dict[int, list[list[str]]]:
    rows = await (await conn.execute("SELECT n, pages FROM work_parts WHERE slug = %s AND n = ANY(%s)", (slug, list(numbers)))).fetchall()
    return {r["n"]: r["pages"] for r in rows}


async def places(conn: Conn, wanted: Sequence[tuple[str, int]]) -> dict[str, dict[str, Any]]:
    """The chapter of one part in each of several works."""
    rows = await (await conn.execute(
        """SELECT p.slug, p.chapter, p.chapter_part, p.chapter_parts FROM work_parts p
           JOIN unnest(%s::text[], %s::int[]) AS w(slug, n) ON w.slug = p.slug AND w.n = p.n""",
        ([s for s, _ in wanted], [n for _, n in wanted]))).fetchall()
    return {r["slug"]: r for r in rows}


async def lease(conn: Conn, slug: str, n: int, seconds: int, max_attempts: int) -> dict[str, Any] | None:
    """Take one part to prepare, unless it is ready, being prepared, or has failed too often."""
    return await (await conn.execute(
        """UPDATE work_parts SET lease_until = now() + %s, attempts = attempts + 1
           WHERE slug = %s AND n = %s AND prepared IS NULL AND attempts < %s AND (lease_until IS NULL OR lease_until < now())
           RETURNING n, pages, chapter""", (timedelta(seconds=seconds), slug, n, max_attempts))).fetchone()


async def ready(conn: Conn, slug: str, n: int, prepared: dict[str, Any]) -> None:
    await conn.execute("UPDATE work_parts SET prepared = %s, lease_until = NULL WHERE slug = %s AND n = %s AND prepared IS NULL", (Jsonb(prepared), slug, n))


async def let_go(conn: Conn, slug: str, n: int, *, count_it: bool) -> None:
    await conn.execute("UPDATE work_parts SET lease_until = NULL, attempts = attempts - %s WHERE slug = %s AND n = %s AND prepared IS NULL", (0 if count_it else 1, slug, n))


async def added_today(conn: Conn, user_id: str) -> int:
    row = await (await conn.execute(
        """SELECT count(*) AS n FROM books b JOIN works w ON w.slug = b.library_slug
           WHERE b.user_id = %s AND b.created_at > now() - INTERVAL '24 hours'""", (user_id,))).fetchone()
    return int(row["n"]) if row else 0


async def first_met_later(conn: Conn, slug: str, read: Sequence[int], found: Sequence[str]) -> dict[str, list[Any]]:
    """Of these words, those that are in none of the parts they have read: word -> the pages of the first parts that have it."""
    rows = await (await conn.execute(
        r"""SELECT word, later.pages FROM unnest(%s::text[]) AS word CROSS JOIN LATERAL (
              SELECT n, pages FROM work_parts WHERE slug = %s AND n <> ALL(%s) AND pages::text ~ ('\m' || word || '\M') ORDER BY n LIMIT 3) AS later
            WHERE NOT EXISTS (SELECT 1 FROM work_parts WHERE slug = %s AND n = ANY(%s) AND pages::text ~ ('\m' || word || '\M'))
            ORDER BY word, later.n""", (list(found), slug, list(read), slug, list(read)))).fetchall()
    parts: dict[str, list[Any]] = {}
    for r in rows:
        parts.setdefault(r["word"], []).append(r["pages"])
    return parts
