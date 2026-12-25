"""Async Postgres pool, sized for serverless behind Neon's PgBouncer pooler."""

from __future__ import annotations

from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.config import get_settings

_pool: AsyncConnectionPool | None = None


class DatabaseNotConfigured(RuntimeError):
    pass


async def get_pool() -> AsyncConnectionPool:
    global _pool
    if _pool is None:
        url = get_settings().database_url
        if not url:
            raise DatabaseNotConfigured("DATABASE_URL is not set")
        pool = AsyncConnectionPool(
            url,
            min_size=0,
            max_size=3,
            timeout=10,
            open=False,
            # Transaction pooling cannot keep server-side prepared statements.
            kwargs={"prepare_threshold": None, "row_factory": dict_row, "connect_timeout": 10},
            check=AsyncConnectionPool.check_connection,
        )
        await pool.open()
        _pool = pool
    return _pool


async def close_pool() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
