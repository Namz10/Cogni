"""Batch jobs book their spend in a local Postgres. The app's own database is in Frankfurt: one round trip per call, behind one lock, adds up."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def use_local_database() -> None:
    """Call before anything reads the settings. Same tables and same spending caps, kept in scratch/batchdb."""
    sys.path.insert(0, str(ROOT / "backend"))
    import pgserver

    server = pgserver.get_server(ROOT / "scratch" / "batchdb", cleanup_mode="stop")
    os.environ["DATABASE_URL"] = os.environ["DATABASE_URL_DIRECT"] = server.get_uri()
    from app.db.migrate import migrate

    migrate(server.get_uri())
