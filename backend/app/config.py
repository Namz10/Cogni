"""Settings from environment variables. A local .env is read in development only."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    env: str
    # repr=False keeps secrets out of logs and tracebacks.
    sarvam_api_key: str = field(repr=False)
    app_secret: str = field(repr=False)
    database_url: str = field(repr=False)
    database_url_direct: str = field(repr=False)
    blob_token: str = field(repr=False)
    cron_secret: str = field(repr=False)
    demo_user_cap_inr: float
    daily_user_cap_inr: float
    global_daily_cap_inr: float
    cassette: str

    @property
    def is_production(self) -> bool:
        return self.env == "production"


@lru_cache
def get_settings() -> Settings:
    if not os.getenv("VERCEL"):
        load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    env = os.getenv("ENV") or ("production" if os.getenv("VERCEL") else "development")
    cassette = os.getenv("CASSETTE") or "off"
    if cassette not in ("off", "record", "replay"):
        raise RuntimeError("CASSETTE must be off, record or replay")
    if env == "production" and cassette != "off":
        raise RuntimeError("CASSETTE must be off in production")
    return Settings(
        env=env,
        sarvam_api_key=os.getenv("SARVAM_API_KEY", ""),
        app_secret=os.getenv("APP_SECRET", ""),
        database_url=os.getenv("DATABASE_URL", ""),
        # Neon's Vercel integration names the direct URL DATABASE_URL_UNPOOLED.
        database_url_direct=os.getenv("DATABASE_URL_DIRECT") or os.getenv("DATABASE_URL_UNPOOLED", ""),
        blob_token=os.getenv("BLOB_READ_WRITE_TOKEN", ""),
        cron_secret=os.getenv("CRON_SECRET", ""),
        demo_user_cap_inr=float(os.getenv("DEMO_USER_CAP_INR") or 10),
        daily_user_cap_inr=float(os.getenv("DAILY_USER_CAP_INR") or 15),
        global_daily_cap_inr=float(os.getenv("GLOBAL_DAILY_CAP_INR") or 100),
        cassette=cassette,
    )
