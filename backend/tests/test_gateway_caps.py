"""Spending caps, retries and logging, using the real SDK over a counted fake transport."""

import asyncio
import json

import httpx
import pytest
from sarvamai import AsyncSarvamAI

from app.errors import AppError
from app.sarvam import gateway as gw
from app.sarvam.gateway import Caller, Gateway

HELLO = [{"role": "user", "content": "hello"}]
REPLY = {"id": "1", "object": "chat.completion", "created": 1, "model": "sarvam-105b",
         "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "hi"}}],
         "usage": {"prompt_tokens": 1000, "completion_tokens": 100, "total_tokens": 1100}}


class Network:
    def __init__(self, *statuses):
        self.statuses, self.hits, self.gate = list(statuses), 0, None

    async def __call__(self, request):
        self.hits += 1
        if self.gate:
            await self.gate.wait()
        status = self.statuses.pop(0) if self.statuses else 200
        if status == "timeout":
            raise httpx.ReadTimeout("slow")
        return httpx.Response(status, json=REPLY if status == 200 else {"error": {"message": "no", "code": "x"}})


def make(*statuses):
    async def no_wait(_):
        pass
    net = Network(*statuses)
    client = AsyncSarvamAI(api_subscription_key="test-key-not-real", httpx_client=httpx.AsyncClient(transport=httpx.MockTransport(net)))
    return net, Gateway(client, no_wait)


@pytest.fixture(autouse=True)
async def clean(query):
    assert (await query("SELECT current_schema() AS s"))[0]["s"].startswith("test_")
    await query("DELETE FROM api_calls")
    yield
    await query("DELETE FROM api_calls")  # money spent here would pause AI for the next test


async def spent(query, inr, user_id=None, age="0 hours"):
    await query("INSERT INTO api_calls (user_id, purpose, product, est_inr, status, created_at) VALUES (%s,'old','x',%s,200, now() - %s::interval)", (user_id, inr, age))


async def refused(gateway, caller, code):
    with pytest.raises(AppError) as e:
        await gateway.chat(caller, purpose="test", messages=HELLO)
    assert (e.value.status, e.value.code) == (402, code)


async def test_success_is_logged_with_the_real_cost(query):
    net, g = make()
    assert (await g.chat(Caller(), purpose="ping", messages=HELLO)).content == "hi"
    row = (await query("SELECT * FROM api_calls"))[0]
    assert (net.hits, row["purpose"], row["product"], row["status"], row["units"]) == (1, "ping", "sarvam-105b", 200, 1100)
    assert row["est_inr"] == pytest.approx(1000 * gw.INR_CHAT_IN + 100 * gw.INR_CHAT_OUT) and row["latency_ms"] is not None


@pytest.mark.parametrize(("is_demo", "cap"), [(True, 10), (False, 15)])
async def test_user_caps_stop_the_call_before_the_network(new_client, query, is_demo, cap):
    c = await new_client("demo" if is_demo else "register")
    await spent(query, cap - 0.001, c.user["id"])
    net, g = make()
    await refused(g, Caller(c.user["id"], is_demo), "user_cap_reached")
    assert net.hits == 0
    assert len(await query("SELECT 1 FROM api_calls")) == 1  # a refused call is not logged as spend


async def test_global_cap_covers_everyone_even_deleted_users(new_client, query):
    gone, c = await new_client(), await new_client()
    await spent(query, 99.999, gone.user["id"])
    await query("DELETE FROM users WHERE id = %s", (gone.user["id"],))
    net, g = make()
    await refused(g, Caller(c.user["id"]), "global_cap_reached")
    assert net.hits == 0


async def test_yesterdays_spend_is_forgotten(query):
    await spent(query, 500, age="25 hours")
    net, g = make()
    await g.chat(Caller(), purpose="test", messages=HELLO)
    assert net.hits == 1


async def test_parallel_calls_cannot_overspend_together(env, query):
    env(GLOBAL_DAILY_CAP_INR=2.4 * 2000 * gw.INR_CHAT_OUT)  # room to reserve two calls, not three
    net, g = make()
    net.gate = asyncio.Event()
    tasks = {asyncio.create_task(g.chat(Caller(), purpose="test", messages=HELLO)) for _ in range(5)}
    pending = tasks
    while len(pending) > 2:
        done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED, timeout=20)
        assert done
    net.gate.set()
    results = await asyncio.gather(*tasks, return_exceptions=True)
    assert net.hits == 2 and sum(isinstance(r, AppError) for r in results) == 3


async def test_busy_errors_are_retried_then_succeed(query):
    net, g = make(429, 503)
    await g.chat(Caller(), purpose="test", messages=HELLO)
    assert net.hits == 3 and len(await query("SELECT 1 FROM api_calls")) == 1


@pytest.mark.parametrize(("status", "hits", "code"), [
    (402, 1, "ai_credits_exhausted"), (400, 1, "ai_rejected"), (403, 1, "ai_rejected"), (500, 1, "ai_unreachable"),
    (429, 3, "ai_busy"), (502, 3, "ai_unreachable")])
async def test_which_errors_are_retried(query, status, hits, code):
    net, g = make(*[status] * 5)
    with pytest.raises(AppError) as e:
        await g.chat(Caller(), purpose="test", messages=HELLO)
    row = (await query("SELECT status, est_inr FROM api_calls"))[0]
    assert (net.hits, e.value.code, row["status"], row["est_inr"]) == (hits, code, status, 0)


async def test_a_timeout_is_not_retried_and_stays_counted(query):
    net, g = make("timeout")
    with pytest.raises(AppError) as e:
        await g.chat(Caller(), purpose="test", messages=HELLO)
    row = (await query("SELECT status, est_inr FROM api_calls"))[0]
    assert e.value.retryable and net.hits == 1 and row["status"] == 0 and row["est_inr"] > 0


async def test_a_burst_waits_its_turn_instead_of_starving_the_database(query):
    net, g = make()
    net.gate = asyncio.Event()
    tasks = [asyncio.create_task(g.chat(Caller(), purpose="test", messages=HELLO)) for _ in range(30)]
    for _ in range(1200):  # up to a minute, for a slow database
        await asyncio.sleep(0.05)
        if net.hits >= gw.MAX_IN_FLIGHT:
            break
    await asyncio.sleep(0.3)
    assert net.hits == gw.MAX_IN_FLIGHT
    net.gate.set()
    await asyncio.gather(*tasks)
    assert net.hits == 30


async def test_an_unreadable_reply_is_a_clean_error_and_stays_counted(query):
    async def odd(_):
        return httpx.Response(200, json={"surprise": True})
    client = AsyncSarvamAI(api_subscription_key="test-key-not-real", httpx_client=httpx.AsyncClient(transport=httpx.MockTransport(odd)))
    with pytest.raises(AppError) as e:
        await Gateway(client).chat(Caller(), purpose="test", messages=HELLO)
    assert e.value.code == "ai_bad_reply" and (await query("SELECT est_inr FROM api_calls"))[0]["est_inr"] > 0


async def test_cassettes_replay_without_network_or_spend(env, query, monkeypatch, tmp_path):
    monkeypatch.setattr(gw, "CASSETTES", tmp_path)
    net, g = make()
    env(CASSETTE="record")
    await g.chat(Caller(), purpose="test", messages=HELLO)
    tape = next(tmp_path.iterdir())
    assert "test-key" not in tape.read_text() and json.loads(tape.read_text())["id"] == "1"
    env(CASSETTE="replay")
    assert (await g.chat(Caller(), purpose="test", messages=HELLO)).content == "hi"
    assert net.hits == 1 and len(await query("SELECT 1 FROM api_calls")) == 1
    with pytest.raises(AppError):
        await g.chat(Caller(), purpose="test", messages=[{"role": "user", "content": "never recorded"}])
