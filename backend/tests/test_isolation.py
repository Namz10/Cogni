"""One reader can never see or change another's data, and other sites cannot write on their behalf."""

import json


async def test_other_readers_records_do_not_exist(new_client):
    a, b = await new_client(), await new_client()
    book = (await a.post("/books", json={"title": "Private"})).json()
    logged = {"book_id": book["id"], "page_from": 1, "page_to": 9}
    first = await a.post("/sessions", json=logged, headers={"Idempotency-Key": "shared-key"})
    assert first.status_code == 201

    assert (await b.get("/books")).json() == []
    for r in (await b.patch(f"/books/{book['id']}", json={"title": "Mine"}), await b.post("/sessions", json=logged)):
        assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
    today = await b.get("/today")
    assert book["id"] not in today.text and today.json()["streak"]["pages_today"] == 0
    assert (await a.get("/books")).json()[0]["title"] == "Private"

    # The same idempotency key from someone else must not return the first reader's session.
    own = (await b.post("/books", json={"title": "Other"})).json()
    r = await b.post("/sessions", json={**logged, "book_id": own["id"]}, headers={"Idempotency-Key": "shared-key"})
    assert r.status_code == 201 and r.json()["id"] != first.json()["id"]


async def test_every_write_needs_the_custom_header(new_client):
    from app.main import app

    c = await new_client()
    book = (await c.post("/books", json={"title": "Mine"})).json()
    del c.headers["X-Cogni-Request"]
    writes = [(m, p) for p, ops in app.openapi()["paths"].items() for m in ops if m != "get"]
    assert len(writes) >= 8
    for method, path in writes:
        url = path.removeprefix("/api/v1").replace("{book_id}", book["id"])
        r = await c.request(method, url, json={"title": "Changed"})
        assert (r.status_code, r.json()["error"]["code"]) == (403, "missing_request_header"), path
    assert (await c.get("/books")).json()[0]["title"] == "Mine"


async def test_every_read_needs_a_login(new_client):
    c = await new_client(None)
    for path in ("/me", "/books", "/today", "/vault", "/reviews/due", "/export.md", *(f"/sessions/x/{p}" for p in ("status", "report", "trace", "recap/audio", "questions/0/audio"))):
        assert (await c.get(path)).status_code == 401


async def test_cookie_and_token_storage(new_client, query, env):
    env(ENV="production")
    c = await new_client(None)
    r = await c.post("/auth/demo", json={})
    cookie = r.headers["set-cookie"]
    assert all(flag in cookie for flag in ("HttpOnly", "Secure", "SameSite=lax", "Path=/"))
    token = cookie.split("=", 1)[1].split(";")[0]
    assert token not in r.text
    assert await query("SELECT 1 FROM auth_sessions WHERE token_hash = %s", (token,)) == []


async def test_passwords_are_hashed_and_logout_revokes(new_client, query):
    c = await new_client(password="correct horse battery")
    row = (await query("SELECT pw_hash FROM users WHERE id = %s", (c.user["id"],)))[0]
    assert row["pw_hash"].startswith("$argon2id$")
    assert "pw_hash" not in json.dumps((await c.get("/me")).json())
    thief = await new_client(None)
    thief.cookies.update(dict(c.cookies))
    assert (await thief.get("/me")).status_code == 200
    assert (await c.post("/auth/logout")).status_code == 204
    assert (await thief.get("/me")).status_code == 401
    ok = await c.post("/auth/login", json={"handle": c.user["handle"].upper(), "password": "correct horse battery"})
    assert ok.status_code == 200 and (await c.get("/me")).json()["id"] == c.user["id"]


async def test_login_is_throttled_per_address(new_client):
    c = await new_client(None)
    codes = [(await c.post("/auth/login", json={"handle": "nobody", "password": "wrong"})).status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]
