from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Header, Response

from app.api.deps import Conn, User, changes
from app.api.schemas import Book, BookIn, BookPatch, LibraryBook, SessionIn, SessionOut, Sitting, Today
from app.db.repos import books
from app.errors import AppError, not_found
from app.services import habit, library
from app.services.auth import new_id

router = APIRouter()


@router.get("/books", response_model=list[Book])
async def list_books(user: User, conn: Conn) -> list[dict[str, Any]]:
    return await books.list_all(conn, user["id"])


@router.post("/books", status_code=201, response_model=Book)
async def add_book(body: BookIn, user: User, conn: Conn) -> dict[str, Any]:
    return await books.create(conn, user["id"], new_id(), body.model_dump())


@router.patch("/books/{book_id}", response_model=Book)
async def patch_book(book_id: str, body: BookPatch, user: User, conn: Conn) -> dict[str, Any]:
    sent = changes(body, frozenset({"author", "total_pages", "hunt_question"}))
    book = await books.get(conn, user["id"], book_id)
    if book is None:
        raise not_found("book")
    merged = {**book, **sent}
    if merged["lens"] == "hunt" and not merged["hunt_question"]:
        raise AppError(422, "hunt_question_required", "What question are you reading for?")
    updated = await books.update(conn, user["id"], book_id, sent)
    if updated is None:
        raise not_found("book")
    return updated


@router.post("/sessions", status_code=201, response_model=SessionOut)
async def log_pages(body: SessionIn, user: User, conn: Conn, response: Response,
                    idempotency_key: Annotated[str | None, Header(min_length=8, max_length=100)] = None) -> dict[str, Any]:
    session, created = await habit.log_pages(conn, user, idempotency_key, **body.model_dump())
    if not created:
        response.status_code = 200
    return session


@router.get("/today", response_model=Today)
async def today(user: User, conn: Conn) -> dict[str, Any]:
    return await habit.today(conn, user)


@router.get("/library", response_model=list[LibraryBook])
async def library_shelf(user: User, conn: Conn) -> list[dict[str, Any]]:
    return await library.shelf(conn, user)


@router.get("/library/{slug}/{sitting}", response_model=Sitting)
async def library_sitting(slug: str, sitting: int, user: User, response: Response) -> dict[str, Any]:
    response.headers["Cache-Control"] = "private, max-age=86400"  # the text never changes
    return library.read(slug, sitting)


@router.post("/library/{slug}/{sitting}/finish", status_code=201, response_model=SessionOut)
async def finish_sitting(slug: str, sitting: int, user: User, conn: Conn, response: Response,
                         idempotency_key: Annotated[str | None, Header(min_length=8, max_length=100)] = None) -> dict[str, Any]:
    session, created = await library.finish(conn, user, slug, sitting, idempotency_key)
    if not created:
        response.status_code = 200
    return session
