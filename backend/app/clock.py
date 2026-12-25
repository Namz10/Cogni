from datetime import UTC, datetime


def utcnow() -> datetime:
    """One place to read the time, so tests can replace it."""
    return datetime.now(UTC)
