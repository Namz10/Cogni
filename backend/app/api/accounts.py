from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request, Response

from app.api.deps import Conn, Reader, User, changes
from app.api.schemas import DemoIn, KeepIn, LoginIn, Me, MePatch, RegisterIn
from app.clock import utcnow
from app.db.repos import memory, reading, users
from app.domain.streak import local_day
from app.errors import AppError
from app.services import auth, capture, vault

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
    user = await auth.create_demo(conn, body.tz, body.speak_lang)
    await auth.start_session(conn, response, user)
    return user


@router.post("/auth/keep", response_model=Me)
async def keep(body: KeepIn, user: User, request: Request, response: Response, conn: Conn) -> dict[str, Any]:
    """Someone trying the sample wants to stay. Everything they did in it stays too."""
    await auth.throttle(conn, request, "register")
    kept = await auth.keep(conn, user, body.handle, body.password)
    await auth.end_session(conn, request, response)
    await auth.start_session(conn, response, kept)
    return kept


@router.post("/auth/logout", status_code=204)
async def logout(request: Request, response: Response, conn: Conn) -> None:
    await auth.end_session(conn, request, response)


@router.delete("/me", status_code=204)
async def delete_me(user: Reader, response: Response) -> None:
    await vault.delete_account(user)
    auth.clear_cookie(response)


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
    if updated["floor_pages"] != user["floor_pages"]:
        await reading.set_floor(conn, user["id"], local_day(utcnow(), updated["tz"], updated["day_cutoff_hours"]), updated["floor_pages"])
    if updated["scheduler"] != user["scheduler"]:
        await memory.rebuild(conn, user["id"], updated["scheduler"])
    return updated
