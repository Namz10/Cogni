"""What the reader said, what the student asked, and the verdicts. Every query is limited to one reader."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta
from typing import Any

from psycopg import AsyncConnection
from psycopg.types.json import Jsonb

Conn = AsyncConnection[dict[str, Any]]
_MINE = "session_id = (SELECT id FROM reading_sessions WHERE user_id = %s AND id = %s)"


async def save_chunk(conn: Conn, user_id: str, session_id: str, seq: int, data: bytes) -> None:
    await conn.execute(
        """INSERT INTO audio_chunks (session_id, seq, data) SELECT id, %s, %s FROM reading_sessions WHERE user_id = %s AND id = %s
           ON CONFLICT (session_id, seq) DO UPDATE SET data = EXCLUDED.data, claimed_until = NULL, created_at = now()""", (seq, data, user_id, session_id))


async def chunk_numbers(conn: Conn, user_id: str, session_id: str) -> set[int]:
    return {r["seq"] for r in await (await conn.execute(f"SELECT seq FROM audio_chunks WHERE {_MINE}", (user_id, session_id))).fetchall()}


async def claim_audio(conn: Conn, user_id: str, session_id: str, seconds: int) -> list[bytes]:
    """Take the whole recording for transcription. A second poll gets nothing until the claim runs out."""
    rows = await (await conn.execute(
        f"UPDATE audio_chunks SET claimed_until = now() + %s WHERE {_MINE} AND (claimed_until IS NULL OR claimed_until < now()) RETURNING seq, data",
        (timedelta(seconds=seconds), user_id, session_id))).fetchall()
    return [bytes(r["data"]) for r in sorted(rows, key=lambda r: r["seq"])]


async def release_audio(conn: Conn, user_id: str, session_id: str) -> None:
    await conn.execute(f"UPDATE audio_chunks SET claimed_until = NULL WHERE {_MINE}", (user_id, session_id))


async def delete_audio(conn: Conn, user_id: str, session_id: str, from_seq: int = 0) -> int:
    return (await conn.execute(f"DELETE FROM audio_chunks WHERE {_MINE} AND seq >= %s", (user_id, session_id, from_seq))).rowcount


async def mark_retold(conn: Conn, user_id: str, session_id: str, done: bool, note: str | None = None) -> None:
    """Leaves `version` alone, because page reading may be running at the same time and relies on it."""
    await conn.execute(
        """UPDATE reading_sessions SET retold_at = CASE WHEN %s THEN now() END, retell_note = %s, judge_attempts = 0,
             state = CASE WHEN state = 'judging' AND NOT %s THEN 'retelling' ELSE state END WHERE user_id = %s AND id = %s""",
        (done, note, done, user_id, session_id))


async def add_utterance(conn: Conn, user_id: str, session_id: str, seq: int, role: str, text: str, source: str, *, lang: str | None = None,
                        idea_id: str | None = None, understanding: str | None = None, context: dict[str, Any] | None = None) -> None:
    await conn.execute(
        """INSERT INTO utterances (id, session_id, idea_id, role, seq, text, lang, input, understanding, context)
           SELECT gen_random_uuid()::text, id, %s, %s, %s, %s, %s, %s, %s, %s FROM reading_sessions WHERE user_id = %s AND id = %s
           ON CONFLICT (session_id, seq) DO UPDATE SET text = EXCLUDED.text, lang = EXCLUDED.lang, input = EXCLUDED.input""",
        (idea_id, role, seq, text, lang, source, understanding, Jsonb(context) if context else None, user_id, session_id))


async def utterances(conn: Conn, user_id: str, session_id: str) -> list[dict[str, Any]]:
    return await (await conn.execute(
        f"SELECT seq, role, text, lang, input, idea_id, understanding, context FROM utterances WHERE {_MINE} ORDER BY seq", (user_id, session_id))).fetchall()


async def forget_dialogue(conn: Conn, user_id: str, session_id: str) -> None:
    await conn.execute(f"DELETE FROM utterances WHERE {_MINE} AND seq > 0", (user_id, session_id))


async def page_ideas(conn: Conn, user_id: str, session_id: str) -> list[dict[str, Any]]:
    return await (await conn.execute(
        """SELECT id, text, text_local, quote, page_no, kind, importance, cue, answer_terms FROM ideas
           WHERE user_id = %s AND session_id = %s AND origin = 'page' AND deleted_at IS NULL ORDER BY importance DESC, page_no, id LIMIT 12""",
        (user_id, session_id))).fetchall()


async def set_verdict(conn: Conn, user_id: str, session_id: str, idea_id: str, label: str, source: str, *, probabilities: dict[str, float] | None = None,
                      threshold: float | None = None, excerpt: str | None = None, note: str | None = None, override_note: str | None = None) -> None:
    await conn.execute("UPDATE verdicts SET is_current = FALSE WHERE user_id = %s AND session_id = %s AND idea_id = %s AND is_current", (user_id, session_id, idea_id))
    await conn.execute(
        """INSERT INTO verdicts (id, user_id, session_id, idea_id, label, probabilities_json, threshold, transcript_excerpt, evidence_note, source, override_note)
           VALUES (gen_random_uuid()::text, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (user_id, session_id, idea_id, label, Jsonb(probabilities) if probabilities else None, threshold, excerpt, note, source, override_note))


async def verdicts(conn: Conn, user_id: str, session_id: str) -> list[dict[str, Any]]:
    return await (await conn.execute(
        """SELECT v.id AS verdict_id, v.idea_id, v.label, v.source, v.probabilities_json AS probabilities, v.threshold, v.transcript_excerpt AS excerpt,
                  v.evidence_note AS note, i.text, i.text_local, i.quote, i.page_no, i.importance
           FROM verdicts v JOIN ideas i ON i.id = v.idea_id
           WHERE v.user_id = %s AND v.session_id = %s AND v.is_current AND i.deleted_at IS NULL ORDER BY i.importance DESC, i.page_no, i.id""",
        (user_id, session_id))).fetchall()


async def verdict(conn: Conn, user_id: str, verdict_id: str) -> dict[str, Any] | None:
    return await (await conn.execute(
        """SELECT v.session_id, v.idea_id, v.label, v.is_current, v.transcript_excerpt AS excerpt, i.importance FROM verdicts v JOIN ideas i ON i.id = v.idea_id
           WHERE v.user_id = %s AND v.id = %s FOR UPDATE OF v""", (user_id, verdict_id))).fetchone()


async def set_queue(conn: Conn, user_id: str, idea_ids: Sequence[str], in_queue: bool) -> None:
    await conn.execute("UPDATE ideas SET in_queue = %s WHERE user_id = %s AND id = ANY(%s)", (in_queue, user_id, list(idea_ids)))


async def set_local_texts(conn: Conn, user_id: str, texts: dict[str, str]) -> None:
    async with conn.cursor() as cur:
        await cur.executemany("UPDATE ideas SET text_local = %s WHERE user_id = %s AND id = %s", [(t, user_id, i) for i, t in texts.items()])


async def takeaways(conn: Conn, user_id: str, book_id: str, limit: int = 3) -> list[str]:
    """The latest ones for this book, oldest first."""
    rows = await (await conn.execute(
        "SELECT takeaway FROM reading_sessions WHERE user_id = %s AND book_id = %s AND state = 'sealed' ORDER BY sealed_at DESC LIMIT %s", (user_id, book_id, limit))).fetchall()
    return [r["takeaway"] for r in reversed(rows)]


async def set_recap(conn: Conn, user_id: str, session_id: str, recap: str) -> None:
    await conn.execute("UPDATE reading_sessions SET recap = %s WHERE user_id = %s AND id = %s", (recap, user_id, session_id))


async def set_spark(conn: Conn, user_id: str, session_id: str, spark: dict[str, Any]) -> None:
    await conn.execute("UPDATE reading_sessions SET spark = %s WHERE user_id = %s AND id = %s", (Jsonb(spark), user_id, session_id))


async def spark(conn: Conn, user_id: str, session_id: str) -> dict[str, Any] | None:
    """Reads the linked idea now, so rewording or deleting it is respected."""
    return await (await conn.execute(
        """SELECT s.spark->>'relation' AS relation, s.spark->>'line' AS line, COALESCE(i.text_local, i.text) AS text, b.title AS book_title
           FROM reading_sessions s JOIN ideas i ON i.id = s.spark->>'idea_id' AND i.user_id = s.user_id AND i.deleted_at IS NULL JOIN books b ON b.id = i.book_id
           WHERE s.user_id = %s AND s.id = %s""", (user_id, session_id))).fetchone()


async def kept_elsewhere(conn: Conn, user_id: str, book_id: str, limit: int) -> list[dict[str, Any]]:
    """The latest ideas this reader showed they kept from other books. One they never mentioned would make a poor "you've met this before"."""
    return await (await conn.execute(
        """SELECT i.id, i.text, b.title AS book_title FROM ideas i JOIN books b ON b.id = i.book_id JOIN reading_sessions s ON s.id = i.session_id
           JOIN verdicts v ON v.idea_id = i.id AND v.is_current AND v.label IN ('recalled', 'recalled_after_cue', 'partial')
           WHERE i.user_id = %s AND i.book_id <> %s AND i.deleted_at IS NULL AND i.origin = 'page' AND s.state = 'sealed'
           ORDER BY s.sealed_at DESC, i.importance DESC, i.id LIMIT %s""", (user_id, book_id, limit))).fetchall()


async def previously(conn: Conn, user_id: str, book_id: str) -> dict[str, Any] | None:
    return await (await conn.execute(
        """SELECT id AS session_id, COALESCE(recap, takeaway) AS text, open_question FROM reading_sessions
           WHERE user_id = %s AND book_id = %s AND state = 'sealed' ORDER BY sealed_at DESC LIMIT 1""", (user_id, book_id))).fetchone()


async def trace(conn: Conn, user_id: str, session_id: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    steps = await (await conn.execute(f"SELECT agent, step, tool, summary FROM agent_traces WHERE {_MINE} ORDER BY id", (user_id, session_id))).fetchall()
    calls = await (await conn.execute(
        f"""SELECT purpose, product, count(*)::int AS calls, sum(est_inr)::float8 AS est_inr,
                   percentile_cont(0.5) WITHIN GROUP (ORDER BY latency_ms)::int AS median_ms
            FROM api_calls WHERE {_MINE} GROUP BY 1, 2 ORDER BY min(id)""", (user_id, session_id))).fetchall()
    return steps, calls
