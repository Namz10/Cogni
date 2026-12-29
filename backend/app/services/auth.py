"""Passwords, session tokens and the per-address throttle."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import secrets
import uuid
from datetime import timedelta
from typing import Any, Literal

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Request, Response
from psycopg import AsyncConnection
from psycopg.errors import UniqueViolation

from app.clock import utcnow
from app.config import get_settings
from app.db.repos import users
from app.errors import AppError

COOKIE = "cogni_session"
LIFETIME = {False: timedelta(days=30), True: timedelta(hours=24)}  # keyed by is_demo
LIMITS = {"login": (10, 15), "register": (10, 60), "demo": (20, 60)}  # (attempts, minutes)
_hasher = PasswordHasher()
_DUMMY_HASH = _hasher.hash(secrets.token_hex(16))  # makes unknown names as slow as wrong passwords
BAD_LOGIN = AppError(401, "bad_credentials", "That name and password don't match.")


def new_id() -> str:
    return uuid.uuid4().hex


def keyed_hash(value: str) -> str:
    secret = get_settings().app_secret
    if len(secret) < 32:
        raise RuntimeError("APP_SECRET must be at least 32 characters")
    return hmac.new(secret.encode(), value.encode(), hashlib.sha256).hexdigest()


def client_address(request: Request) -> str:
    # On Vercel this header is set by the platform; a caller cannot forge it.
    return request.headers.get("x-real-ip") or (request.client.host if request.client else "unknown")


async def throttle(conn: AsyncConnection[dict[str, Any]], request: Request, kind: Literal["login", "register", "demo"]) -> None:
    """Record the attempt and commit it, so a failed login still counts."""
    limit, minutes = LIMITS[kind]
    count = await users.record_attempt(conn, keyed_hash("ip:" + client_address(request)), kind, timedelta(minutes=minutes))
    await conn.commit()
    if count > limit:
        raise AppError(429, "too_many_attempts", "Too many tries. Wait a few minutes.", True)


async def register(conn: AsyncConnection[dict[str, Any]], handle: str, password: str, tz: str, speak_lang: str) -> dict[str, Any]:
    pw_hash = await asyncio.to_thread(_hasher.hash, password)
    try:
        return await users.create(conn, new_id(), handle, pw_hash, tz, speak_lang, is_demo=False)
    except UniqueViolation:
        raise AppError(409, "handle_taken", "That name is taken. Try another.") from None


async def keep(conn: AsyncConnection[dict[str, Any]], user: dict[str, Any], handle: str, password: str) -> dict[str, Any]:
    """The sample becomes an account."""
    if not user["is_demo"]:
        raise AppError(409, "not_a_sample", "This is your account already.")
    pw_hash = await asyncio.to_thread(_hasher.hash, password)
    try:
        return await users.update(conn, user["id"], {"handle": handle, "pw_hash": pw_hash, "is_demo": False})
    except UniqueViolation:
        raise AppError(409, "handle_taken", "That name is taken. Try another.") from None


async def login(conn: AsyncConnection[dict[str, Any]], handle: str, password: str) -> dict[str, Any]:
    found = await users.credentials(conn, handle)
    stored = found["pw_hash"] if found and found["pw_hash"] else None
    try:
        await asyncio.to_thread(_hasher.verify, stored or _DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        raise BAD_LOGIN from None
    if not found or not stored:
        raise BAD_LOGIN
    user = await users.get(conn, found["id"])
    assert user is not None
    return user


async def create_demo(conn: AsyncConnection[dict[str, Any]], tz: str, speak_lang: str) -> dict[str, Any]:
    await users.delete_expired(conn)
    user = await users.create(conn, new_id(), f"demo-{secrets.token_hex(8)}", None, tz, speak_lang, is_demo=True)
    return user


async def start_session(conn: AsyncConnection[dict[str, Any]], response: Response, user: dict[str, Any]) -> None:
    token = secrets.token_urlsafe(32)
    life = LIFETIME[user["is_demo"]]
    await users.add_session(conn, user["id"], keyed_hash("session:" + token), utcnow() + life)
    response.set_cookie(COOKIE, token, max_age=int(life.total_seconds()), path="/", httponly=True, samesite="lax",
                        secure=get_settings().is_production)


async def end_session(conn: AsyncConnection[dict[str, Any]], request: Request, response: Response) -> None:
    if token := request.cookies.get(COOKIE):
        await users.delete_session(conn, keyed_hash("session:" + token))
    clear_cookie(response)


def clear_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE, path="/", httponly=True, samesite="lax", secure=get_settings().is_production)
