"""Shared helpers for the standalone Phase 1.1 Sarvam spikes (not production code)."""

from __future__ import annotations

import json
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from dotenv import dotenv_values
from sarvamai import SarvamAI

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "eval" / "spikes"
SCRATCH = ROOT / "scratch"  # gitignored: generated audio, PDFs, ZIPs
PASSAGES = ROOT / "eval" / "passages"
PAGES = ROOT / "eval" / "pages"

for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252

_KEY = dotenv_values(ROOT / ".env").get("SARVAM_API_KEY") or ""


def client(timeout: float = 90.0) -> SarvamAI:
    if not _KEY:
        sys.exit("SARVAM_API_KEY is missing from .env")
    return SarvamAI(api_subscription_key=_KEY, timeout=timeout)


def timed(fn: Callable[[], Any]) -> tuple[Any, int]:
    start = time.perf_counter()
    result = fn()
    return result, round((time.perf_counter() - start) * 1000)


def attempt(fn: Callable[[], Any]) -> tuple[Any | None, int, str | None]:
    """Like timed(), but returns the error text: failures are findings in a spike."""
    start = time.perf_counter()
    try:
        return fn(), round((time.perf_counter() - start) * 1000), None
    except Exception as exc:  # noqa: BLE001
        detail = f"{type(exc).__name__} {getattr(exc, 'status_code', '')} {getattr(exc, 'body', exc)}"
        return None, round((time.perf_counter() - start) * 1000), detail[:600]


def save(name: str, checks: dict[str, bool], data: dict[str, Any]) -> None:
    """Write the evidence file and exit non-zero when a check fails."""
    OUT.mkdir(parents=True, exist_ok=True)
    text = json.dumps({"spike": name, "checks": checks, **data}, ensure_ascii=False, indent=2)
    if _KEY and _KEY in text:
        sys.exit("refusing to write: output contains the API key")
    (OUT / f"{name}.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)
    failed = [k for k, ok in checks.items() if not ok]
    if failed:
        sys.exit(f"FAILED: {failed}")
