"""A stand-in for Sarvam's servers. The app's gateway, the real SDK and the request bodies are all exercised."""

import json
import re

import httpx
from sarvamai import AsyncSarvamAI

from app.sarvam.gateway import gateway


def tool_calls(*calls):
    return [{"id": f"c{i}", "type": "function", "function": {"name": n, "arguments": a if isinstance(a, str) else json.dumps(a)}} for i, (n, a) in enumerate(calls)]


def idea(quote, page, text="People are made to work together with one another", **kw):
    return {"text": text, "quote": quote, "page": page, "kind": "claim", "importance": 3, "cue": "What are people made for?",
            "answer_terms": ["work together"], "keyterms": [], **kw}


class FakeSarvam:
    def __init__(self, pages):
        self.pages = pages  # texts by position in the submitted PDF, from 1
        self.jobs = {}  # idempotency key -> job id
        self.parse_calls = self.running_polls = self.failing_jobs = 0
        self.script = []  # tool calls per Archivist step; once empty, the model commits
        self.chats, self.decisions, self.languages = [], [], []
        self.nouls = {"quote": 0.97, "question": 0.03, "idea": 0.9}  # by the key in state
        self.chat_status = 200

    def patch(self, monkeypatch):
        http = httpx.AsyncClient(transport=httpx.MockTransport(self._handle))
        monkeypatch.setattr(gateway, "_client", AsyncSarvamAI(api_subscription_key="test-key-not-real", httpx_client=http))

        async def no_wait(_):
            pass
        monkeypatch.setattr(gateway, "_sleep", no_wait)

    async def _handle(self, request):
        path = request.url.path
        if path.endswith("/job/parse"):
            self.parse_calls += 1
            self.languages.append(re.search(rb'name="language".*?\r\n\r\n([\w-]+)', request.content, re.DOTALL).group(1).decode())
            assert b"sarvam-vision" not in request.content
            job = self.jobs.setdefault(request.headers["Idempotency-Key"], f"job{len(self.jobs) + 1}")
            return httpx.Response(200, json={"job_id": job, "run_id": "r", "status": "pending"})
        if path.endswith("/status"):
            state = "completed"
            if self.running_polls:
                self.running_polls -= 1
                state = "running"
            elif self.failing_jobs:
                self.failing_jobs -= 1
                state = "failed"
            return httpx.Response(200, json={"job_id": "j", "status": state, "usage": {}, "created_at": "", "updated_at": ""})
        if path.endswith("/results"):
            pages = [{"page_num": n, "blocks": [
                {"text": "RUNNING HEADER", "layout_tag": "header", "reading_order": 1}, {"text": t, "layout_tag": "paragraph", "reading_order": 2}]}
                for n, t in self.pages.items()]
            return httpx.Response(200, json={"job_id": "j", "type": "digitise", "status": "completed", "usage": {}, "documents": [{"pages": pages}]})
        body = json.loads(request.content)
        if "questions" in body:
            self.decisions.append(body)
            value = next(v for k, v in self.nouls.items() if k in body["state"])
            value = value(body) if callable(value) else value
            return httpx.Response(200, json={"answers": {q: {"type": "noul", "noul": value} for q in body["questions"]}, "model": "sarvam-prism", "usage": {"input_tokens": 50, "output_tokens": 0}})
        self.chats.append(body)
        if self.chat_status != 200:
            return httpx.Response(self.chat_status, json={"error": {"message": "no", "code": "x"}})
        calls = self.script.pop(0) if self.script else tool_calls(("commit_ideas", {}))
        return httpx.Response(200, json={"id": "1", "object": "chat.completion", "created": 1, "model": body["model"], "choices": [
            {"index": 0, "finish_reason": "tool_calls", "message": {"role": "assistant", "content": "", "tool_calls": calls}}],
            "usage": {"prompt_tokens": 900, "completion_tokens": 200, "total_tokens": 1100}})
