"""Setup shared by the live evals: the app on the path, UTF-8 output, an event loop psycopg accepts."""

import asyncio
import json
import sys
from collections.abc import Coroutine
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "scripts")]
from _localdb import use_local_database  # noqa: E402

use_local_database()
sys.stdout.reconfigure(encoding="utf-8")
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


def save(name: str, data: Any) -> None:
    (ROOT / "eval" / name).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def run(main: Coroutine[Any, Any, None]) -> None:
    from app.db.pool import close_pool

    async def wrapped() -> None:
        try:
            await main
        finally:
            await close_pool()
    asyncio.run(wrapped())
