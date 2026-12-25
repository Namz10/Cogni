from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request, Response

from app.api.deps import Conn, User, changes
from app.api.schemas import DemoIn, LoginIn, Me, MePatch, RegisterIn
from app.db.repos import memory, users
from app.errors import AppError
from app.services import auth, capture

router = APIRouter()


@router.post("/auth/register", status_code=201, response_model=Me)
async def register(body: RegisterIn, request: Request, response: Response, conn: Conn) -> dict[str, Any]:
    await auth.throttle(conn, request, "register")
    user = await auth.register(conn, body.handle, body.password, body.tz, body.speak_lang)
    await auth.start_session(conn, response, user)
    return user


@router.post("/auth/login", response_model=Me)
async def login(body: LoginIn, request: Request, response: Response, conn: Conn) -> dict[str, Any]:
    await auth.throttle(conn, request, "login")
    user = await auth.login(conn, body.handle, body.password)
    await auth.start_session(conn, response, user)
    return user


@router.post("/auth/demo", status_code=201, response_model=Me)
async def demo(body: DemoIn, request: Request, response: Response, conn: Conn) -> dict[str, Any]:
    await auth.throttle(conn, request, "demo")
    await capture.sweep()  # the throttle committed, so no transaction is open here
    user = await auth.create_demo(conn, body.tz)
    await auth.start_session(conn, response, user)
    return user


@router.post("/auth/logout", status_code=204)
async def logout(request: Request, response: Response, conn: Conn) -> None:
    await auth.end_session(conn, request, response)


@router.get("/me", response_model=Me)
async def me(user: User) -> dict[str, Any]:
    return user


@router.patch("/me", response_model=Me)
async def patch_me(body: MePatch, user: User, conn: Conn) -> dict[str, Any]:
    sent = changes(body)
    merged = {**user, **sent}
    if merged["goal_pages"] < merged["floor_pages"]:
        raise AppError(422, "goal_below_floor", "Your goal can't be lower than your minimum.")
    updated = await users.update(conn, user["id"], sent)
    if updated["scheduler"] != user["scheduler"]:
        await memory.rebuild(conn, user["id"], updated["scheduler"])
    return updated
