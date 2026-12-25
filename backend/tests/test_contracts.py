"""Every failure has one shape: {"error": {"code", "message", "retryable"}}."""

import httpx
import pytest
from fastapi import FastAPI
from pydantic import ValidationError

from app import errors
from app.api import schemas
from app.sarvam.gateway import Caller, Gateway


def error(r, status, code):
    body = r.json()
    assert r.status_code == status, r.text
    assert set(body) == {"error"} and set(body["error"]) == {"code", "message", "retryable"}
    assert body["error"]["code"] == code
    schemas.ErrorResponse.model_validate(body)


async def test_401_409_404_405_422(new_client):
    c = await new_client(None)
    error(await c.get("/me"), 401, "not_signed_in")
    error(await c.post("/auth/login", json={"handle": "ghost", "password": "x"}), 401, "bad_credentials")
    taken = await new_client()
    error(await c.post("/auth/register", json={"handle": taken.user["handle"], "password": "long enough"}), 409, "handle_taken")
    error(await c.get("/nope"), 404, "not_found")
    error(await c.delete("/today"), 405, "method_not_allowed")
    error(await taken.patch("/me", json={}), 422, "nothing_to_change")
    error(await taken.patch("/me", json={"tz": None}), 422, "invalid_request")
    error(await taken.patch("/me", json={"goal_pages": 1}), 422, "goal_below_floor")
    error(await taken.patch("/me", json={"is_demo": False}), 422, "invalid_request")


async def test_validation_errors_never_echo_a_password(new_client):
    c = await new_client(None)
    r = await c.post("/auth/register", json={"handle": "someone", "password": "hunter2"})
    error(r, 422, "invalid_request")
    assert "hunter2" not in r.text


async def test_402_when_the_cap_is_reached(env):
    env(GLOBAL_DAILY_CAP_INR=0)
    app = FastAPI()
    errors.install(app)

    @app.get("/ai")
    async def ai():
        await Gateway().chat(Caller(), purpose="test", messages=[{"role": "user", "content": "hi"}])

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test") as c:
        error(await c.get("/ai"), 402, "global_cap_reached")


async def test_a_lost_database_is_a_retryable_503(new_client, monkeypatch):
    from psycopg_pool import PoolTimeout

    from app.api import deps

    async def down():
        raise PoolTimeout("host secret.example")

    c = await new_client()
    monkeypatch.setattr(deps, "get_pool", down)
    r = await c.get("/today")
    error(r, 503, "database_unavailable")
    assert r.json()["error"]["retryable"] and "secret.example" not in r.text


@pytest.mark.parametrize(("model", "body"), [
    (schemas.SessionIn, {"book_id": "b", "page_from": 9, "page_to": 3}),
    (schemas.SessionIn, {"book_id": "b", "page_from": 0, "page_to": 3}),
    (schemas.SessionIn, {"book_id": "b", "page_from": 1, "page_to": 3, "user_id": "someone-else"}),
    (schemas.BookIn, {"title": "   "}),
    (schemas.BookIn, {"title": "x", "lens": "hunt"}),
    (schemas.RegisterIn, {"handle": "ok-name", "password": "long enough", "tz": "Mars/Olympus"}),
])
def test_bad_requests_are_refused(model, body):
    with pytest.raises(ValidationError):
        model.model_validate(body)
