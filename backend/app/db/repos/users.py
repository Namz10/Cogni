from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from psycopg import AsyncConnection, sql

Conn = AsyncConnection[dict[str, Any]]
# pw_hash is deliberately absent: only credentials() can read it.
COLUMNS = "id, handle, tz, speak_lang, day_cutoff_hours, floor_pages, goal_pages, scheduler, review_cap, is_demo"


async def create(conn: Conn, user_id: str, handle: str, pw_hash: str | None, tz: str, speak_lang: str, *, is_demo: bool) -> dict[str, Any]:
    cur = await conn.execute(
        f"INSERT INTO users (id, handle, pw_hash, tz, speak_lang, is_demo) VALUES (%s, %s, %s, %s, %s, %s) RETURNING {COLUMNS}",
        (user_id, handle, pw_hash, tz, speak_lang, is_demo))
    row = await cur.fetchone()
    assert row is not None
    return row


async def get(conn: Conn, user_id: str) -> dict[str, Any] | None:
    return await (await conn.execute(f"SELECT {COLUMNS} FROM users WHERE id = %s", (user_id,))).fetchone()


async def credentials(conn: Conn, handle: str) -> dict[str, Any] | None:
    return await (await conn.execute("SELECT id, pw_hash FROM users WHERE handle = %s", (handle,))).fetchone()


async def by_token(conn: Conn, token_hash: str) -> dict[str, Any] | None:
    cur = await conn.execute(
        f"""SELECT {', '.join('u.' + c.strip() for c in COLUMNS.split(','))}
            FROM auth_sessions a JOIN users u ON u.id = a.user_id WHERE a.token_hash = %s AND a.expires_at > now()""", (token_hash,))
    return await cur.fetchone()


async def update(conn: Conn, user_id: str, changes: dict[str, Any]) -> dict[str, Any]:
    query = sql.SQL("UPDATE users SET {} WHERE id = %s RETURNING {}").format(
        sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(k)) for k in changes), sql.SQL(COLUMNS))
    row = await (await conn.execute(query, (*changes.values(), user_id))).fetchone()
    assert row is not None
    return row


async def lock(conn: Conn, user_id: str) -> None:
    await conn.execute("SELECT 1 FROM users WHERE id = %s FOR UPDATE", (user_id,))


async def delete_expired(conn: Conn) -> None:
    """Remove day-old demo accounts with everything they own, and stale login records."""
    # An account with a stored upload waits for purge.sweep(), or the file would be orphaned.
    await conn.execute(
        """DELETE FROM users u WHERE is_demo AND created_at < now() - INTERVAL '24 hours'
           AND NOT EXISTS (SELECT 1 FROM page_assets p WHERE p.user_id = u.id AND p.path IS NOT NULL)""")
    await conn.execute("DELETE FROM auth_sessions WHERE expires_at < now()")
    await conn.execute("DELETE FROM auth_attempts WHERE created_at < now() - INTERVAL '24 hours'")


async def add_session(conn: Conn, user_id: str, token_hash: str, expires_at: datetime) -> None:
    await conn.execute("INSERT INTO auth_sessions (token_hash, user_id, expires_at) VALUES (%s, %s, %s)", (token_hash, user_id, expires_at))


async def delete_session(conn: Conn, token_hash: str) -> None:
    await conn.execute("DELETE FROM auth_sessions WHERE token_hash = %s", (token_hash,))


async def record_attempt(conn: Conn, ip_hash: str, kind: str, window: timedelta) -> int:
    """Add an attempt and return how many there have been in the window, including this one."""
    await conn.execute("INSERT INTO auth_attempts (ip_hash, kind) VALUES (%s, %s)", (ip_hash, kind))
    row = await (await conn.execute(
        "SELECT count(*) AS n FROM auth_attempts WHERE ip_hash = %s AND kind = %s AND created_at > now() - %s", (ip_hash, kind, window))).fetchone()
    assert row is not None
    return int(row["n"])
