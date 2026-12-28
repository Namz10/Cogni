"""One error shape for the whole API: {"error": {"code", "message", "retryable"}}."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg import OperationalError
from starlette.exceptions import HTTPException

log = logging.getLogger("cogni")


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str, retryable: bool = False) -> None:
        super().__init__(f"{status} {code}")
        self.status, self.code, self.message, self.retryable = status, code, message, retryable


def not_found(what: str) -> AppError:
    what = {"sitting": "part of the book", "session": "reading"}.get(what, what)  # our words for them mean nothing to a reader
    # Also used for other people's records, so ids cannot be probed.
    return AppError(404, "not_found", f"That {what} doesn't exist.")


def error_response(status: int, code: str, message: str, retryable: bool = False) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message, "retryable": retryable}}, status_code=status)


def install(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app(_: Request, e: AppError) -> JSONResponse:
        return error_response(e.status, e.code, e.message, e.retryable)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, e: RequestValidationError) -> JSONResponse:
        # Name the fields but never echo the input: it may be a password.
        first = e.errors()[0]
        where = ".".join(str(p) for p in first["loc"] if p != "body")
        return error_response(422, "invalid_request", f"{where}: {first['msg']}" if where else str(first["msg"]))

    @app.exception_handler(HTTPException)
    async def _http(_: Request, e: HTTPException) -> JSONResponse:
        code = {404: "not_found", 405: "method_not_allowed"}.get(e.status_code, "http_error")
        return error_response(e.status_code, code, str(e.detail))

    @app.exception_handler(OperationalError)
    async def _database(_: Request, e: OperationalError) -> JSONResponse:
        log.error("database %s", type(e).__name__)  # the message can contain the host name
        return error_response(503, "database_unavailable", "Cogni can't reach its database. Try again.", True)

    @app.exception_handler(Exception)
    async def _crash(request: Request, e: Exception) -> JSONResponse:
        log.error("unhandled %s on %s %s", type(e).__name__, request.method, request.url.path)
        return error_response(500, "server_error", "Something failed on our side. Your saved pages are safe.", True)
