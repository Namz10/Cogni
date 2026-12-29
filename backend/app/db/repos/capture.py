"""Page capture: uploaded pages, the per-session lease, and the ideas they produce."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from typing import Any

from psycopg import AsyncConnection
from psycopg.types.json import Jsonb

Conn = AsyncConnection[dict[str, Any]]
# "probing" was the step where a check asked questions. Such a session goes on to its results.
_SESSION = """s.id, s.book_id, CASE WHEN s.state = 'probing' THEN 'sealing' ELSE s.state END AS state, s.version, s.page_from, s.page_to, s.lens, s.hunt_question, s.keyterms, s.verified_pages,
  s.extract_attempts, s.rejected_count, s.capture_note, s.retake_request, s.lease_until > now() AS leased,
  b.title AS book_title, b.book_lang, b.library_slug, b.total_pages,
  (SELECT count(*) FROM ideas i WHERE i.session_id = s.id AND i.origin = 'page' AND i.deleted_at IS NULL) AS ideas_count,
  s.retold_at IS NOT NULL AS retold, COALESCE(EXTRACT(EPOCH FROM now() - s.retold_at), 0)::float8 AS retold_seconds,
  s.retell_note, s.judge_attempts, s.takeaway, s.open_question, s.pages_counted, s.action_line, s.checking,
  (SELECT count(*) FROM audio_chunks a WHERE a.session_id = s.id) AS clips,
  EXISTS (SELECT 1 FROM utterances u WHERE u.session_id = s.id AND u.seq = 0) AS has_retelling"""


async def session(conn: Conn, user_id: str, session_id: str, *, lock: bool = False) -> dict[str, Any] | None:
    return await (await conn.execute(
        f"SELECT {_SESSION} FROM reading_sessions s JOIN books b ON b.id = s.book_id WHERE s.user_id = %s AND s.id = %s{' FOR UPDATE OF s' if lock else ''}",
        (user_id, session_id))).fetchone()


async def update_session(conn: Conn, user_id: str, session_id: str, version: int, **changes: Any) -> bool:
    """Optimistic lock: applies only if nobody changed the session since `version` was read."""
    columns = ("state", "verified_pages", "keyterms", "retake_request", "capture_note", "rejected_count", "extract_attempts",
               "judge_attempts", "retell_note", "action_line", "open_question", "sealed_at", "checking")
    assert changes.keys() <= set(columns)
    values = [Jsonb(v) if k in ("keyterms", "retake_request") and v is not None else v for k, v in changes.items()]
    sets = "".join(f", {k} = %s" for k in changes)
    cur = await conn.execute(
        f"UPDATE reading_sessions SET version = version + 1, lease_until = NULL{sets} WHERE user_id = %s AND id = %s AND version = %s",  # noqa: S608
        (*values, user_id, session_id, version))
    return cur.rowcount == 1


async def take_lease(conn: Conn, user_id: str, session_id: str, version: int, seconds: int) -> bool:
    cur = await conn.execute(
        """UPDATE reading_sessions SET version = version + 1, lease_until = now() + %s
           WHERE user_id = %s AND id = %s AND version = %s AND (lease_until IS NULL OR lease_until < now())""",
        (timedelta(seconds=seconds), user_id, session_id, version))
    return cur.rowcount == 1


async def pages(conn: Conn, user_id: str, session_id: str) -> list[dict[str, Any]]:
    return await (await conn.execute(
        """SELECT id, page_no, path, sha256, remote_job_id, status, ocr_text, position, attempts, extracted,
                  EXTRACT(EPOCH FROM now() - created_at)::float8 AS age_seconds
           FROM page_assets WHERE user_id = %s AND session_id = %s ORDER BY position, page_no""", (user_id, session_id))).fetchall()


async def add_pages(conn: Conn, user_id: str, session_id: str, rows: Sequence[dict[str, Any]]) -> None:
    async with conn.cursor() as cur:
        await cur.executemany(
            """INSERT INTO page_assets (id, user_id, session_id, page_no, sha256, position, status, ocr_text, purge_after)
               VALUES (%(id)s, %(user_id)s, %(session_id)s, %(page_no)s, %(sha256)s, %(position)s, %(status)s, %(ocr_text)s, now() + INTERVAL '24 hours')""",
            [{**r, "user_id": user_id, "session_id": session_id} for r in rows])


async def delete_pages(conn: Conn, user_id: str, ids: Sequence[str]) -> None:
    await conn.execute("DELETE FROM page_assets WHERE user_id = %s AND id = ANY(%s)", (user_id, list(ids)))


async def set_path(conn: Conn, user_id: str, ids: Sequence[str], path: str | None) -> None:
    await conn.execute("UPDATE page_assets SET path = %s WHERE user_id = %s AND id = ANY(%s)", (path, user_id, list(ids)))


async def begin_attempt(conn: Conn, user_id: str, ids: Sequence[str]) -> None:
    """Counted before submitting, so a crash in between still uses the same idempotency key next time."""
    await conn.execute("UPDATE page_assets SET attempts = attempts + 1, status = 'uploaded', remote_job_id = NULL WHERE user_id = %s AND id = ANY(%s)", (user_id, list(ids)))


async def set_job(conn: Conn, user_id: str, ids: Sequence[str], job_id: str) -> None:
    await conn.execute("UPDATE page_assets SET remote_job_id = %s, status = 'parsing' WHERE user_id = %s AND id = ANY(%s)", (job_id, user_id, list(ids)))


async def set_text(conn: Conn, user_id: str, page_id: str, text: str | None) -> None:
    await conn.execute("UPDATE page_assets SET status = %s, ocr_text = %s WHERE user_id = %s AND id = %s",
                       ("parsed" if text else "failed", text or None, user_id, page_id))


async def mark_extracted(conn: Conn, user_id: str, ids: Sequence[str]) -> None:
    await conn.execute("UPDATE page_assets SET extracted = TRUE WHERE user_id = %s AND id = ANY(%s)", (user_id, list(ids)))


async def mark_failed(conn: Conn, user_id: str, ids: Sequence[str]) -> None:
    await conn.execute("UPDATE page_assets SET status = 'failed', ocr_text = NULL WHERE user_id = %s AND id = ANY(%s)", (user_id, list(ids)))


async def cached(conn: Conn, user_id: str, hashes: Sequence[str], lang: str) -> dict[str, str]:
    rows = await (await conn.execute(
        "SELECT sha256, ocr_json FROM parse_cache WHERE user_id = %s AND book_lang = %s AND sha256 = ANY(%s) AND expires_at > now()",
        (user_id, lang, list(hashes)))).fetchall()
    return {r["sha256"]: r["ocr_json"]["text"] for r in rows}


async def cache(conn: Conn, user_id: str, sha256: str, lang: str, text: str) -> None:
    await conn.execute(
        """INSERT INTO parse_cache (user_id, sha256, book_lang, ocr_json, expires_at) VALUES (%s, %s, %s, %s, now() + INTERVAL '24 hours')
           ON CONFLICT (user_id, sha256, book_lang) DO UPDATE SET ocr_json = EXCLUDED.ocr_json, created_at = now(), expires_at = EXCLUDED.expires_at""",
        (user_id, sha256, lang, Jsonb({"text": text})))


async def book_terms(conn: Conn, user_id: str, book_id: str) -> list[str]:
    rows = await (await conn.execute(
        """SELECT DISTINCT t.term FROM reading_sessions s CROSS JOIN LATERAL jsonb_array_elements_text(s.keyterms) AS t(term)
           WHERE s.user_id = %s AND s.book_id = %s ORDER BY 1 LIMIT 100""", (user_id, book_id))).fetchall()
    return [r["term"] for r in rows]


async def idea_texts(conn: Conn, user_id: str, session_id: str) -> list[str]:
    rows = await (await conn.execute("SELECT text FROM ideas WHERE user_id = %s AND session_id = %s AND deleted_at IS NULL", (user_id, session_id))).fetchall()
    return [r["text"] for r in rows]


async def add_ideas(conn: Conn, user_id: str, book_id: str, session_id: str, rows: Sequence[dict[str, Any]]) -> None:
    async with conn.cursor() as cur:
        await cur.executemany(
            """INSERT INTO ideas (id, user_id, book_id, session_id, text, quote, page_no, origin, kind, importance, in_queue, cue, answer_terms, verify_score)
               VALUES (%(id)s, %(user_id)s, %(book_id)s, %(session_id)s, %(text)s, %(quote)s, %(page_no)s, 'page', %(kind)s, %(importance)s,
                       %(in_queue)s, %(cue)s, %(answer_terms)s, %(verify_score)s)""",
            [{**r, "answer_terms": Jsonb(r["answer_terms"]), "user_id": user_id, "book_id": book_id, "session_id": session_id} for r in rows])


async def add_own_words(conn: Conn, user_id: str, book_id: str, session_id: str, idea_id: str, text: str, cue: str) -> None:
    """The reader's own sentence: never checked against the book, and never shown as if it were."""
    await conn.execute(
        """INSERT INTO ideas (id, user_id, book_id, session_id, text, origin, kind, importance, in_queue, cue)
           VALUES (%s, %s, %s, %s, %s, 'own_words', 'takeaway', 3, TRUE, %s)""", (idea_id, user_id, book_id, session_id, text, cue))


async def add_traces(conn: Conn, session_id: str, steps: Sequence[tuple[str, int, str | None, str]]) -> None:
    async with conn.cursor() as cur:
        await cur.executemany("INSERT INTO agent_traces (session_id, agent, step, tool, summary) VALUES (%s, %s, %s, %s, %s)", [(session_id, *s) for s in steps])


async def expired_files(conn: Conn) -> list[str]:
    rows = await (await conn.execute("SELECT DISTINCT path FROM page_assets WHERE purge_after < now() AND path IS NOT NULL LIMIT 20")).fetchall()
    return [r["path"] for r in rows]


async def forget_file(conn: Conn, path: str) -> None:
    await conn.execute("UPDATE page_assets SET path = NULL WHERE path = %s", (path,))


async def purge_text(conn: Conn) -> None:
    await conn.execute("UPDATE page_assets SET ocr_text = NULL, status = 'purged' WHERE purge_after < now() AND ocr_text IS NOT NULL")
    await conn.execute("DELETE FROM parse_cache WHERE expires_at < now()")
    await conn.execute("DELETE FROM doubt_pages WHERE purge_after < now()")
    await conn.execute("DELETE FROM doubts WHERE NOT found AND created_at < now() - INTERVAL '7 days'")  # never listed, so nobody could delete them
    await conn.execute("DELETE FROM audio_chunks WHERE created_at < now() - INTERVAL '24 hours'")


async def purge_session_text(conn: Conn, user_id: str, session_id: str) -> None:
    """For Seal: once a session is closed, only its short quotes remain."""
    await conn.execute(
        "DELETE FROM parse_cache c USING page_assets p WHERE c.user_id = p.user_id AND c.sha256 = p.sha256 AND p.user_id = %s AND p.session_id = %s", (user_id, session_id))
    await conn.execute("UPDATE page_assets SET ocr_text = NULL, status = 'purged' WHERE user_id = %s AND session_id = %s AND ocr_text IS NOT NULL", (user_id, session_id))
