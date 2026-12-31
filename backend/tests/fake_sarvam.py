"""A stand-in for Sarvam's servers. The app's gateway, the real SDK and the request bodies are all exercised."""

import base64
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


def _a_name(body):
    """A stand-in for Prism's judgement: a word that is somewhere inside one of its lines, and not only at the start of them, is a name."""
    said = {}
    for q, asked in body["questions"].items():
        name = re.search(r", is (\S+) the name", asked["instructions"])[1]
        said[q] = 0.97 if any(re.search(rf"\w\W+{re.escape(name)}\b", line) for line in body["state"][f"lines_{q[1:]}"]) else 0.03
    return said


class FakeSarvam:
    def __init__(self, pages):
        self.pages = pages  # texts by position in the submitted PDF, from 1
        self.jobs = {}  # idempotency key -> job id
        self.parse_calls = self.running_polls = self.failing_jobs = 0
        self.script = []  # tool calls per Archivist step; once empty, the model commits
        self.chats, self.decisions, self.languages = [], [], []
        self.nouls = {"quote": 0.97, "question": 0.03, "idea": 0.9, "first": 0.9, "friends_reply": 0.05, "what_they_said": 0.02, "passage": 0.97, "line": 0.9}  # by the key in state
        self.chat_status = self.speech_status = 200
        self.heard = {}  # transcript by audio bytes
        self.transcribed, self.spoken, self.translated = [], [], []
        self.labels = {}  # top label by a phrase in the question; anything else is recalled
        self.probability = 0.95
        self.axo, self.axo_requests = "Oh, that sounds sad. Why do you think that happens?", []
        self.pointed_words = "marcus expects rude  people"
        self.doubt = lambda body: {"asks": "", "status": "answer", "quote": " ".join(re.sub(r"<[^>]+>", " ", body["messages"][1]["content"]).split()[:8]), "answer": "It means they are afraid."}
        self.doubt_kinds, self.doubts, self.embedded, self.dictated = {}, [], [], []  # kind by a phrase in the question; anything else asks for a word
        self.judged = {"secret": 0.05, "later": 0.05, "solve": 0.05, "more": 0.05, "tease": 0.05, "denies": 0.05, "responds": 0.95}  # what Prism says of a draft; or a function of the request
        self.lost = "explain me this"  # a question that asks nothing in particular
        self.same_language = 0.95
        self.could_answer = 0.05  # whether the pages could have answered a question that was refused
        self.in_story = _a_name  # whether a word first met on later pages is a name from the story
        self.asides = []  # the telling and the translating, kept apart so that a test can count the rest
        self.told = []  # what a friend would hear about the pages; nothing, and the Archivist reads them alone
        self.together = []  # a whole check's ideas in the reader's language; nothing, and they are translated one by one
        self.recap = "A recap."  # what a chat without tools says
        self.curious = {}  # by a phrase in a question that brings a reader back: (ahead, matters, comes_up, answered)
        self.link = {"today": 0, "earlier": 0, "relation": "agrees", "line": ""}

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
        if path.endswith("/speech-to-text"):
            self.transcribed.append(request.content)
            if self.speech_status != 200:
                return httpx.Response(self.speech_status, json={"error": {"message": "no", "code": "x"}})
            text = next((t for audio, t in self.heard.items() if audio in request.content), "")
            return httpx.Response(200, json={"request_id": "r", "transcript": text, "language_code": "hi-IN"})
        if path.endswith("/v2/dictate"):
            self.dictated.append(request.content)
            text = next((t for audio, t in self.heard.items() if audio in request.content), "")
            return httpx.Response(self.speech_status, json={"request_id": "r", "text": text, "transcript": text, "language_code": "hi-IN", "model": "dictate:v1", "corrections": [], "usage": {"audio_duration_s": 3.0, "words": 5}})
        body = json.loads(request.content)
        if path.endswith("/v2/embeddings"):
            self.embedded.append(body)
            return httpx.Response(200, json={"data": [{"index": i, "embedding": self._embed(t)} for i, t in enumerate(body["input"])], "usage": {"total_tokens": 40}})
        if path.endswith("/text-to-speech/stream"):
            self.spoken.append(body)
            return httpx.Response(self.speech_status, content=b"\x00\x01" * 4000 if self.speech_status == 200 else b"{}")
        if path.endswith("/text-to-speech"):
            self.spoken.append(body)
            return httpx.Response(200, json={"request_id": "r", "audios": [base64.b64encode(b"ID3sound").decode()]})
        if path.endswith("/translate"):
            self.translated.append(body)
            return httpx.Response(200, json={"request_id": "r", "translated_text": "अनुवाद: " + body["input"], "source_language_code": "en-IN"})
        if "questions" in body and any(q["type"] == "choice" for q in body["questions"].values()):
            self.decisions.append(body)
            if "word" in body["questions"].get("k", {}).get("criteria", {}):
                top = next((kind for phrase, kind in self.doubt_kinds.items() if phrase in body["state"]["question"]), "word")
                self.labels = {**self.labels, "part-way through a book": top}
            return httpx.Response(200, json={"answers": {n: self._choose(q) if q["type"] == "choice" else {"type": "noul", "noul": (0.9 if n == "lost" else 0.1) if self.lost in body["state"]["question"] else 0.4} for n, q in body["questions"].items()}, "model": "sarvam-prism", "usage": {"input_tokens": 90, "output_tokens": 0}})
        if "what_they_read" in body.get("state", {}):
            self.decisions.append(body)
            order = ("ahead", "matters", "comes_up", "answered")
            order += ("known",)
            views = {n: 0.1 if n.startswith("known") else next((v for phrase, v in self.curious.items() if phrase in q["instructions"]), (0.1, 0.9, 0.9, 0.9))[order.index(n.rpartition("_")[0])] for n, q in body["questions"].items()}
            return httpx.Response(200, json={"answers": {n: {"type": "noul", "noul": v} for n, v in views.items()}, "model": "sarvam-prism", "usage": {"input_tokens": 50, "output_tokens": 0}})
        if "questions" in body:
            self.decisions.append(body)
            told = body["questions"]
            if set(body["state"]) == {"question", "answer"}:
                return httpx.Response(200, json={"answers": {"q": {"type": "noul", "noul": self.same_language(body) if callable(self.same_language) else self.same_language}}, "model": "sarvam-prism", "usage": {"input_tokens": 50, "output_tokens": 0}})
            if "responds" in told or "pages_read" in body["state"] or "lines_0" in body["state"]:
                views = self.judged if "responds" in told else self.could_answer if "pages_read" in body["state"] else self.in_story
                views = views(body) if callable(views) else views
                return httpx.Response(200, json={"answers": {q: {"type": "noul", "noul": views[q] if isinstance(views, dict) else views} for q in told}, "model": "sarvam-prism", "usage": {"input_tokens": 50, "output_tokens": 0}})
            value = next(v for k, v in self.nouls.items() if k in body["state"])
            value = value(body) if callable(value) else value
            return httpx.Response(200, json={"answers": {q: {"type": "noul", "noul": value} for q in body["questions"]}, "model": "sarvam-prism", "usage": {"input_tokens": 50, "output_tokens": 0}})
        side = body["messages"][0]["content"].startswith(("Someone read these pages", "Translate these sentences"))
        (self.asides if side else self.chats).append(body)
        if self.chat_status != 200:
            return httpx.Response(self.chat_status, json={"error": {"message": "no", "code": "x"}})
        tools = {t["function"]["name"] for t in body.get("tools") or []}
        told = body["messages"][0]["content"]
        if told.startswith("Someone read these pages"):
            return self._say(body, [], json.dumps({"told": self.told}))
        if told.startswith("Translate these sentences"):
            return self._say(body, [], json.dumps({"lines": self.together}, ensure_ascii=False))
        if told.startswith("You explain a book"):
            self.doubts.append(body)
            said = self.doubt(body) if callable(self.doubt) else self.doubt
            return self._say(body, [], said if isinstance(said, str) else json.dumps(said, ensure_ascii=False))
        if body["model"] == "sarvam-105b-conversations":
            self.axo_requests.append(body)
            return self._say(body, [], self.axo(body) if callable(self.axo) else self.axo)
        if "link" in tools:
            return self._say(body, tool_calls(("link", self.link)))
        if "point_out" in tools:
            return self._say(body, tool_calls(("point_out", {"matches": [{"idea": 1, "words": self.pointed_words, "difference": "You said X; the page says Y."}]})))
        if not tools:
            return self._say(body, [], self.recap)
        calls = self.script.pop(0) if self.script else tool_calls(("commit_ideas", {}))
        return self._say(body, calls)

    @staticmethod
    def _embed(text):
        """Texts that share words are close."""
        vector = [0.001] * 768
        for word in re.findall(r"\w{4,}", text.lower()):
            vector[sum(ord(c) * 31**i for i, c in enumerate(word)) % 768] += 1.0
        return vector

    @staticmethod
    def _say(body, calls, content=""):
        return httpx.Response(200, json={"id": "1", "object": "chat.completion", "created": 1, "model": body["model"], "choices": [
            {"index": 0, "finish_reason": "tool_calls" if calls else "stop", "message": {"role": "assistant", "content": content, "tool_calls": calls or None}}],
            "usage": {"prompt_tokens": 900, "completion_tokens": 200, "total_tokens": 1100}})

    def _choose(self, question):
        options = list(question["criteria"])
        top = next((label for phrase, label in self.labels.items() if phrase in question["instructions"] and label in options), options[0])
        rest = (1 - self.probability) / (len(options) - 1)
        return {"type": "choice", "choice": top, "confidence": self.probability, "probabilities": {o: self.probability if o == top else rest for o in options}}
