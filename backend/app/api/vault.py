from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Header, Response

from app.api.deps import Reader, changes
from app.api.schemas import DueReview, IdeaPatch, Reviewed, ReviewIn, VaultIdea
from app.db.pool import transaction
from app.db.repos import vault as repo
from app.services import vault

router = APIRouter()


@router.get("/reviews/due", response_model=list[DueReview])
async def due(user: Reader) -> list[dict[str, Any]]:
    return await vault.due(user)


@router.post("/reviews/{idea_id}", response_model=Reviewed)
async def review(idea_id: str, body: ReviewIn, user: Reader,
                 idempotency_key: Annotated[str | None, Header(min_length=8, max_length=100)] = None) -> dict[str, Any]:
    return await vault.answer(user, idea_id, idempotency_key, body.text, body.self_rating)


@router.get("/vault", response_model=list[VaultIdea])
async def ideas(user: Reader) -> list[dict[str, Any]]:
    async with transaction() as conn:
        return await repo.ideas(conn, user["id"])


@router.patch("/ideas/{idea_id}", response_model=VaultIdea)
async def change(idea_id: str, body: IdeaPatch, user: Reader) -> dict[str, Any]:
    return await vault.change(user, idea_id, changes(body))


@router.delete("/ideas/{idea_id}", status_code=204)
async def remove(idea_id: str, user: Reader) -> None:
    await vault.remove(user, idea_id)


@router.get("/export.md")
async def export(user: Reader) -> Response:
    return Response(await vault.export(user), media_type="text/markdown; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="cogni.md"'})
