from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Header, Response

from app.api.deps import Conn, Reader, User, changes
from app.api.schemas import Book, BookIn, BookPatch, FindIn, Finished, FoundBook, FoundBooks, LibraryBook, OpenIn, SessionIn, SessionOut, Sitting, Today
from app.db.pool import transaction
from app.db.repos import books, reading
from app.errors import AppError, not_found
from app.services import habit, hooks, library, nudges, vault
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


@router.get("/books/{book_id}/finished", response_model=Finished | None)
async def finished_book(book_id: str, user: User, conn: Conn) -> dict[str, Any] | None:
    """What reading it came to, for a book only the reader can say is over."""
    return await reading.whole_book(conn, user["id"], book_id)


@router.delete("/books/{book_id}", status_code=204)
async def remove_book(book_id: str, user: Reader) -> None:
    await vault.remove_book(user, book_id)


@router.post("/sessions", status_code=201, response_model=SessionOut)
async def log_pages(body: SessionIn, user: User, conn: Conn, response: Response,
                    idempotency_key: Annotated[str | None, Header(min_length=8, max_length=100)] = None) -> dict[str, Any]:
    session, created = await habit.log_pages(conn, user, idempotency_key, **body.model_dump())
    if not created:
        response.status_code = 200
    return session


@router.get("/today", response_model=Today)
async def today(user: User, conn: Conn) -> dict[str, Any]:
    now = await habit.today(conn, user)
    book, page = now["active_book"], (now["next_page"] or 1) - 1
    return {**now, "hook": await hooks.waiting(conn, user["id"], book["id"], page) if book and page else None}


@router.get("/library", response_model=list[LibraryBook])
async def library_shelf(user: User, conn: Conn) -> list[dict[str, Any]]:
    return await library.shelf(conn, user)


@router.get("/classics", response_model=list[FoundBook])
async def classics(user: User) -> list[dict[str, Any]]:
    """Whole books in Indian languages that open here."""
    return library.classics()


@router.get("/library/{slug}/{sitting}", response_model=Sitting)
async def library_sitting(slug: str, sitting: int, user: User, conn: Conn, response: Response) -> dict[str, Any]:
    response.headers["Cache-Control"] = "private, max-age=86400"  # the text never changes
    return await library.read(conn, slug, sitting)


@router.post("/library/find", response_model=FoundBooks)
async def find_book(body: FindIn, user: Reader) -> dict[str, Any]:
    """Free books that match a title and author. Nothing is fetched yet: the reader says which one is theirs."""
    return await library.find(user, body.title, body.author)


@router.post("/library/open", status_code=201, response_model=Book)
async def open_book(body: OpenIn, user: Reader) -> dict[str, Any]:
    return await library.open_book(user, body.ref)


@router.post("/library/{slug}/{sitting}/prepare", status_code=204)
async def prepare_sitting(slug: str, sitting: int, user: Reader) -> None:
    """Sent when a sitting is opened. It takes a few seconds, and the reader never waits for it."""
    await library.prepare(user, slug, sitting)


@router.post("/library/{slug}/{sitting}/finish", status_code=201, response_model=SessionOut)
async def finish_sitting(slug: str, sitting: int, user: Reader, response: Response,
                         idempotency_key: Annotated[str | None, Header(min_length=8, max_length=100)] = None) -> dict[str, Any]:
    """The book was closed: count these pages. What to do with them is the reader's next choice."""
    async with transaction() as conn:
        session, created = await library.finish(conn, user, slug, sitting, idempotency_key)
    if created:
        await nudges.finished_reading(user)
    else:
        response.status_code = 200
    return session
