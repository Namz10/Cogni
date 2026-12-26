"""Prism: calibrated probabilities for narrow questions. It never writes text."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import BaseModel
from sarvamai import AsyncSarvamAI

from app.sarvam.gateway import INR_PRISM_IN, Caller, Cost, gateway

MODEL = "sarvam-prism"
RECALL_CRITERIA = {
    "recalled": "The retelling clearly states this idea, in any wording or language",
    "partial": "The retelling states part of it, or states it vaguely",
    "contradicted": "The retelling states something that conflicts with this idea",
    "absent": "The retelling does not address this idea at all",
}

# Prism reads the option names too: with the verdict names as options it was right less often (eval/probes.py).
PROBE_CRITERIA = {
    "explained": "The answer states this idea, in any words or language, including when it corrects an earlier mistake",
    "partial": "The answer touches part of this idea, or is vague or unsure about it",
    "conflicts": "The answer states something that conflicts with this idea",
    "no_answer": "The answer is only yes, no, I don't know, or is about something else",
}
_PROBE_LABELS = {"explained": "recalled_after_cue", "partial": "partial", "conflicts": "still_contradicted", "no_answer": "could_not_answer"}


async def _ask(caller: Caller, purpose: str, state: dict[str, Any], questions: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    request = {"model": MODEL, "state": state, "questions": questions}

    async def send(client: AsyncSarvamAI, options: dict[str, Any]) -> BaseModel:
        return await client.decisions.create(**request, request_options=options)  # type: ignore[arg-type]

    def price(body: dict[str, Any]) -> Cost:
        tokens = body["usage"]["input_tokens"]
        return Cost(tokens, tokens * INR_PRISM_IN)

    body = await gateway.call(caller, purpose=purpose, product=MODEL, request=request, send=send, price=price, timeout=20,
                              reserve=len(json.dumps(request, ensure_ascii=False)) * INR_PRISM_IN)
    return dict(body["answers"])


async def _yes(caller: Caller, purpose: str, state: dict[str, Any], question: str) -> float:
    answers = await _ask(caller, purpose, state, {"q": {"type": "noul", "instructions": question}})
    return float(answers["q"]["noul"])


async def quote_support_noul(caller: Caller, quote: str, claim: str) -> float:
    """The state holds only the quote. With the whole page, a wrong quote could be excused by its surroundings."""
    return await _yes(caller, "quote_support", {"quote": quote}, f"Does this quote directly support this statement: {claim}")


async def leak_noul(caller: Caller, outgoing: str, idea: str) -> float:
    return await _yes(caller, "leak_check", {"question": outgoing}, f"Does this question state or give away this answer: {idea}")


async def answers_question_noul(caller: Caller, idea: str, question: str) -> float:
    return await _yes(caller, "hunt_relevance", {"idea": idea}, f"Does this idea help answer the question: {question}")


async def translated_quote_noul(caller: Caller, takeaway: str, quotes: Sequence[str]) -> float:
    """The highest probability that the takeaway only translates one of the quotes."""
    answers = await _ask(caller, "seal_translation", {"takeaway": takeaway}, {
        f"q{n}": {"type": "noul", "instructions": f"Is this takeaway merely a direct translation of this sentence, rather than the reader's own summary: {q}"}
        for n, q in enumerate(quotes)})
    return max(float(a["noul"]) for a in answers.values())


async def reason_or_example_noul(caller: Caller, retelling: str, idea: str) -> float:
    return await _yes(caller, "reason_or_example", {"retelling": retelling}, f"Did the reader support this idea with a reason or an example: {idea}")


async def related_noul(caller: Caller, today: str, earlier: str, relation: str) -> float:
    how = "make the same point" if relation == "agrees" else "disagree about the same thing"
    return await _yes(caller, "spark_check", {"first": today, "second": earlier}, f"Do these two ideas really {how}, beyond sharing a word or a mood?")


async def judge_ideas(caller: Caller, *, book_title: str, lens: str, retelling: str, ideas: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, float]]:
    """Probabilities of recalled, partial, contradicted and absent for each idea id."""
    questions = {f"idea_{n}": {
        "type": "choice", "criteria": RECALL_CRITERIA,
        "instructions": f'The reader retold a passage. Idea: {i["text"]} (Source quote: "{i["quote"]}"). How does the reader\'s retelling treat this idea?',
    } for n, i in enumerate(ideas)}
    answers = await _ask(caller, "judge_ideas", {"book_title": book_title, "lens": lens, "retelling": retelling}, questions)
    return {str(i["id"]): dict(answers[f"idea_{n}"]["probabilities"]) for n, i in enumerate(ideas)}


async def judge_probe(caller: Caller, *, question: str, answer: str, idea: Mapping[str, Any]) -> dict[str, float]:
    """Grade an answer to the student. The earlier retelling is left out: with it, a corrected mistake still counted against the reader."""
    answers = await _ask(caller, "judge_probe", {"question": question, "reader_answer": answer}, {"probe": {
        "type": "choice", "criteria": PROBE_CRITERIA,
        "instructions": f'Idea: {idea["text"]} (Source quote: "{idea["quote"]}"). How does reader_answer treat this idea? '
                        "The question is context: its words are not the reader's."}})
    return {_PROBE_LABELS[k]: p for k, p in answers["probe"]["probabilities"].items()}
