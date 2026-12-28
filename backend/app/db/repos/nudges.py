"""Devices that agreed to be called back, and when to call."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from psycopg import AsyncConnection

Conn = AsyncConnection[dict[str, Any]]


async def add_device(conn: Conn, user_id: str, endpoint: str, p256dh: str, auth: str) -> None:
    """A browser has one address. If someone else signs in on it, it is theirs from then on."""
    await conn.execute(
        """INSERT INTO push_devices (endpoint, user_id, p256dh, auth) VALUES (%s, %s, %s, %s)
           ON CONFLICT (endpoint) DO UPDATE SET user_id = EXCLUDED.user_id, p256dh = EXCLUDED.p256dh, auth = EXCLUDED.auth""", (endpoint, user_id, p256dh, auth))


async def forget_device(conn: Conn, user_id: str, endpoint: str) -> None:
    await conn.execute("DELETE FROM push_devices WHERE user_id = %s AND endpoint = %s", (user_id, endpoint))


async def devices(conn: Conn, user_id: str) -> list[dict[str, Any]]:
    return await (await conn.execute("SELECT endpoint, p256dh, auth FROM push_devices WHERE user_id = %s ORDER BY created_at DESC LIMIT 5", (user_id,))).fetchall()


async def readings(conn: Conn, user_id: str) -> list[dict[str, Any]]:
    """The latest readings, oldest first."""
    rows = await (await conn.execute("SELECT id, book_id, created_at FROM reading_sessions WHERE user_id = %s ORDER BY created_at DESC, id LIMIT 10", (user_id,))).fetchall()
    return rows[::-1]


async def get(conn: Conn, user_id: str) -> dict[str, Any] | None:
    return await (await conn.execute("SELECT session_id, sent, due_at FROM nudges WHERE user_id = %s", (user_id,))).fetchone()


async def plan(conn: Conn, user_id: str, session_id: str, sent: int, due_at: datetime | None) -> None:
    await conn.execute(
        """INSERT INTO nudges (user_id, session_id, sent, due_at) VALUES (%s, %s, %s, %s)
           ON CONFLICT (user_id) DO UPDATE SET session_id = EXCLUDED.session_id, sent = EXCLUDED.sent, due_at = EXCLUDED.due_at""", (user_id, session_id, sent, due_at))


async def cancel(conn: Conn, user_id: str) -> None:
    await conn.execute("UPDATE nudges SET due_at = NULL WHERE user_id = %s AND due_at IS NOT NULL", (user_id,))


async def take_due(conn: Conn, now: datetime, limit: int) -> list[dict[str, Any]]:
    """Each due call once, even if two runs overlap. Taking it also clears it, so a crash can only lose a call, never repeat one."""
    return await (await conn.execute(
        """UPDATE nudges n SET due_at = NULL, sent = sent + 1 FROM reading_sessions s
           WHERE s.id = n.session_id AND n.user_id IN (
             SELECT d.user_id FROM nudges d WHERE d.due_at <= %s AND d.due_at > %s - INTERVAL '12 hours' AND EXISTS (SELECT 1 FROM push_devices p WHERE p.user_id = d.user_id)
             ORDER BY d.due_at LIMIT %s FOR UPDATE SKIP LOCKED)
           RETURNING n.user_id, n.session_id, n.sent, s.book_id""", (now, now, limit))).fetchall()
