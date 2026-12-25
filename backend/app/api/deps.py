from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import Depends, Request
from psycopg import AsyncConnection
from pydantic import BaseModel

from app.db.pool import DatabaseNotConfigured, get_pool, transaction
from app.db.repos import users
from app.errors import AppError
from app.services import auth


async def connection() -> AsyncIterator[AsyncConnection[dict[str, Any]]]:
    """One transaction per request: commits on success, rolls back on any error."""
    try:
        pool = await get_pool()
    except DatabaseNotConfigured:
        raise AppError(503, "database_unavailable", "Cogni can't reach its database.", True) from None
    async with pool.connection() as conn:
        yield conn


Conn = Annotated[AsyncConnection[dict[str, Any]], Depends(connection, scope="function")]


async def current_user(request: Request, conn: Conn) -> dict[str, Any]:
    token = request.cookies.get(auth.COOKIE)
    user = await users.by_token(conn, auth.keyed_hash("session:" + token)) if token else None
    if user is None:
        raise AppError(401, "not_signed_in", "Sign in to continue.")
    return user


User = Annotated[dict[str, Any], Depends(current_user)]


async def reader(request: Request) -> dict[str, Any]:
    """Like current_user, but holds no connection afterwards. For routes that call other services."""
    async with transaction() as conn:
        return await current_user(request, conn)


Reader = Annotated[dict[str, Any], Depends(reader)]


def changes(patch: BaseModel, nullable: frozenset[str] = frozenset()) -> dict[str, Any]:
    """The fields a PATCH actually sent. Null is only allowed where the column allows it."""
    sent = patch.model_dump(exclude_unset=True)
    if not sent:
        raise AppError(422, "nothing_to_change", "Nothing to change.")
    for name, value in sent.items():
        if value is None and name not in nullable:
            raise AppError(422, "invalid_request", f"{name}: can't be empty")
    return sent
