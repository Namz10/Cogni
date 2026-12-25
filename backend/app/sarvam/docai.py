"""Document AI Parse: submit once, poll, then read the text of each page."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel
from sarvamai import AsyncSarvamAI

from app.sarvam.gateway import Caller, Cost, gateway

PRODUCT = "sarvam-vision-v1"  # the API's default. We never send a model name: "sarvam-vision" is refused with 400.
INR_PER_PAGE = 0.5
FINISHED = frozenset({"completed", "partially_completed"})
FAILED = frozenset({"failed", "rejected"})


@dataclass(frozen=True)
class JobStatus:
    finished: bool
    failed: bool
    error_code: str | None


async def submit(caller: Caller, pdf: bytes, pages: int, language: str, idempotency_key: str) -> str:
    """Start a job and return its id. Repeating the key returns the same job, so it is billed once."""

    async def send(client: AsyncSarvamAI, options: dict[str, Any]) -> BaseModel:
        return await client.doc_ai.parse(file=[("pages.pdf", pdf, "application/pdf")], language=language, output_format="json",
                                         idempotency_key=idempotency_key, request_options=options)  # type: ignore[arg-type]

    body = await gateway.call(
        caller, purpose="read_pages", product=PRODUCT, request={"sha256": hashlib.sha256(pdf).hexdigest(), "language": language},
        reserve=pages * INR_PER_PAGE, send=send, price=lambda _: Cost(pages, pages * INR_PER_PAGE), timeout=60)
    return str(body["job_id"])


async def status(caller: Caller, job_id: str) -> JobStatus:
    async def send(client: AsyncSarvamAI, options: dict[str, Any]) -> BaseModel:
        return await client.doc_ai.get_status(job_id=job_id, request_options=options)  # type: ignore[arg-type]

    body = await gateway.call(caller, purpose="read_pages_status", product=PRODUCT, request={"status": job_id}, reserve=0, send=send,
                              price=lambda _: Cost(0, 0), timeout=20)
    return JobStatus(body["status"] in FINISHED, body["status"] in FAILED, (body.get("error") or {}).get("code"))


async def page_texts(caller: Caller, job_id: str) -> dict[int, str]:
    """Text by position in the PDF, from 1. Running headers and footers are left out."""

    async def send(client: AsyncSarvamAI, options: dict[str, Any]) -> BaseModel:
        return await client.doc_ai.get_results(job_id=job_id, request_options=options)  # type: ignore[arg-type, return-value]

    body = await gateway.call(caller, purpose="read_pages_result", product=PRODUCT, request={"results": job_id}, reserve=0, send=send,
                              price=lambda _: Cost(0, 0), timeout=30)
    texts: dict[int, str] = {}
    for page in body["documents"][0].get("pages") or []:
        blocks = sorted(page.get("blocks") or [], key=lambda b: b.get("reading_order") or 0)
        texts[page["page_num"]] = "\n".join(
            b["text"].strip() for b in blocks if b.get("text") and b.get("layout_tag") not in ("header", "footer", "page-number"))
    return texts
