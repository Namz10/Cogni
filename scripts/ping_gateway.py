"""One real call through the app's own gateway, then read back its api_calls row."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "backend"))
from app.db.pool import close_pool, get_pool  # noqa: E402
from app.sarvam.gateway import Caller, gateway  # noqa: E402


async def main() -> None:
    try:
        reply = await gateway.chat(Caller(), purpose="ping", messages=[{"role": "user", "content": "Reply with the single word: ready"}], max_tokens=20)
        print("reply:", reply.content, "| finish:", reply.finish_reason)
        async with (await get_pool()).connection() as conn:
            row = await (await conn.execute("SELECT id, purpose, product, units, est_inr, latency_ms, status FROM api_calls ORDER BY id DESC LIMIT 1")).fetchone()
            print("api_calls:", row)
    finally:
        await close_pool()


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
