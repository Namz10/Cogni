"""Apply numbered SQL migrations once each: python -m app.db.migrate (run from backend/)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import psycopg

from app.config import get_settings

MIGRATIONS = Path(__file__).parent / "migrations"


def expected() -> list[str]:
    return [p.name for p in sorted(MIGRATIONS.glob("*.sql"))]


def migrate(url: str) -> list[str]:
    """Apply pending migrations in one transaction. Needs the direct URL, not the pooler."""
    applied: list[str] = []
    with psycopg.connect(url, connect_timeout=15) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(hashtext('cogni_migrate'))")
        conn.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
            name TEXT PRIMARY KEY, sha256 TEXT NOT NULL, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())""")
        done = dict(conn.execute("SELECT name, sha256 FROM schema_migrations").fetchall())
        for path in sorted(MIGRATIONS.glob("*.sql")):
            sql = path.read_text(encoding="utf-8")
            digest = hashlib.sha256(sql.encode()).hexdigest()
            if path.name in done:
                if done[path.name] != digest:
                    raise RuntimeError(f"{path.name} changed after it was applied; add a new migration instead")
                continue
            conn.execute(sql)  # type: ignore[arg-type]
            conn.execute("INSERT INTO schema_migrations (name, sha256) VALUES (%s, %s)", (path.name, digest))
            applied.append(path.name)
    return applied


if __name__ == "__main__":
    direct = get_settings().database_url_direct
    if not direct:
        raise SystemExit("DATABASE_URL_DIRECT is not set")
    print("applied:", migrate(direct) or "nothing, already up to date")
