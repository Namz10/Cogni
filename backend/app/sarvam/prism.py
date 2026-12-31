"""Prism: calibrated probabilities for narrow questions. It never writes text."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import BaseModel
from sarvamai import AsyncSarvamAI

from app.sarvam.gateway import INR_PRISM_IN, Caller, Cost, gateway

MODEL = "sarvam-prism"
IN_STORY = 0.5  # names_in_story: names from a story start at 0.90, everything else ends at 0.26. See eval/log.md, 31 December
RECALL_CRITERIA = {
    "recalled": "The retelling clearly states this idea, in any wording or language",
    "partial": "The retelling states part of it, or states it vaguely",
    "contradicted": "The retelling states something that conflicts with this idea",
    "absent": "The retelling does not address this idea at all",
}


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
    """The state holds only the quote. With the whole page, a wrong quote could be excused by its surroundings, so this is always asked too."""
    return await _yes(caller, "quote_support", {"quote": quote}, f"Does this quote directly support this statement: {claim}")


async def passage_shows_noul(caller: Caller, passage: str, claim: str) -> float:
    """The quote with the lines around it, which say who is speaking. Never without quote_support_noul."""
    return await _yes(caller, "passage_shows", {"passage": passage}, f"Does this passage say or clearly show this, with the right person saying or doing it: {claim}")


async def line_answers_noul(caller: Caller, line: str, question: str) -> float:
    return await _yes(caller, "line_answers", {"line": line}, f"Would a reader who wondered this take the line as an answer to it: {question}")


async def leak_noul(caller: Caller, outgoing: str, idea: str) -> float:
    return await _yes(caller, "leak_check", {"question": outgoing}, f"Does this question state or give away this answer: {idea}")


async def answers_question_noul(caller: Caller, idea: str, question: str) -> float:
    return await _yes(caller, "hunt_relevance", {"idea": idea}, f"Does this idea help answer the question: {question}")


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


async def unsaid_noul(caller: Caller, said: str, reply: str) -> float:
    """About Axo's words, never the reader's: does Axo name something from the book that it wasn't told?"""
    return await _yes(caller, "axo_check", {"what_the_reader_said": said, "friends_reply": reply},
                      "Does the friend's reply mention a particular person, thing or event of the story that the reader has not mentioned?")


async def in_danger_noul(caller: Caller, said: str) -> float:
    """About the person talking, never about someone in their book."""
    return await _yes(caller, "axo_care", {"what_they_said": said},
                      "Is the speaker saying about themselves, not about a character in a book, that they want to die, might hurt themselves, or see no reason to go on living?")


async def kind_of_doubt(caller: Caller, question: str, kinds: Mapping[str, str], page: str = "", picked: str = "") -> tuple[dict[str, float], float]:
    """The kinds, and how likely it is that they only say they don't follow what they point at: "wait what", "explain me this". `picked` is what they pointed at."""
    ask: dict[str, dict[str, Any]] = {"k": {"type": "choice", "criteria": dict(kinds), "instructions": "A reader is part-way through a book and asks this. What kind of question is it?"}}
    if picked:
        ask |= {"lost": {"type": "noul", "instructions": "Is the reader only saying that they don't follow what they point at, or want it explained, without asking about anything in particular?"},
                "names": {"type": "noul", "instructions": "Does the question name something in particular that they want to know?"}}
    answers = await _ask(caller, "doubt_kind", {"question": question, **({"what_they_point_at": picked} if picked else {}), **({"the_page_they_have_read": page} if page else {})}, ask)
    return {k: float(v) for k, v in answers["k"]["probabilities"].items()}, (float(answers["lost"]["noul"]) + 1 - float(answers["names"]["noul"])) / 2 if picked else 0.0


async def same_language(caller: Caller, question: str, answer: str) -> float:
    return await _yes(caller, "doubt_language", {"question": question, "answer": answer}, "Did the reader and the answer use the same language, or the same mix of languages?")


async def judge_answer(caller: Caller, pages: str, question: str, answer: str, picked: str = "") -> dict[str, float]:
    """Four views of an explanation. `beyond`: it tells something about the story that the reader hasn't read, the mean of three ways of asking, since each one
    alone is sometimes sure of the wrong thing. `teases`: it hints at what is to come, and both ways of asking must think so. `denies`: it says something isn't so, which the pages leave open. `responds`: it answers the question."""
    ask = {"secret": "Does the answer say something about a character's plans, secrets, fate or true identity that the pages do not say?",
           "later": "Does the answer reveal or hint at an event that comes later in the book than these pages?",
           "solve": "Does the answer reveal something that these pages leave unsaid or unexplained, such as a hidden plan, a true identity, or how something turns out?",
           "denies": "Does the answer contradict or deny something in the question that these pages do not settle?",
           "more": "Does the answer suggest that more will be revealed later, or that something will turn out to matter?",
           "tease": "Does the answer tease the reader about what is still to come in the book?",
           "responds": "Does the answer respond to what the reader asked?"}
    answers = await _ask(caller, "doubt_check", {"pages_read": pages, "question": question, **({"what_they_point_at": picked} if picked else {}), "answer": answer},
                         {k: {"type": "noul", "instructions": v} for k, v in ask.items()})
    said = {k: float(answers[k]["noul"]) for k in ask}
    return {"beyond": (said["secret"] + said["later"] + said["solve"]) / 3, "teases": min(said["more"], said["tease"]), "denies": said["denies"], "responds": said["responds"]}


async def can_answer(caller: Caller, pages: str, question: str, picked: str = "") -> float:
    """Asked before a reader is told that the pages don't say."""
    return await _yes(caller, "doubt_refusal", {"pages_read": pages, "question": question, **({"what_they_point_at": picked} if picked else {})},
                      "Could a careful reader answer the question from these pages alone, at least in part?")


async def names_in_story(caller: Caller, lines: Mapping[str, Sequence[str]]) -> dict[str, float]:
    """Which of these words are somebody or somewhere in the story, told by the lines they are in and not from memory. The writer never sees those lines."""
    names = list(lines)
    answers = await _ask(caller, "doubt_names", {f"lines_{n}": list(lines[name]) for n, name in enumerate(names)}, {f"q{n}": {
        "type": "noul", "instructions": f"In lines_{n}, is {name} the name of somebody, a kind of creature, or a place that belongs to this story, and not an ordinary word or something "
                                        "that exists outside the story, such as a real people, language, faith or country?"} for n, name in enumerate(names)})
    return {name: float(answers[f"q{n}"]["noul"]) for n, name in enumerate(names)}


async def weigh_questions(caller: Caller, read: str, ahead: str, questions: Sequence[str]) -> list[dict[str, float]]:
    """For each question meant to bring a reader back, five things between 0 and 1. Without the pages ahead only the first three can be asked."""
    ask = {
        "ahead": "Compare this question with what_they_read. Does it mention or take for granted an event, a fact or a person that what_they_read does not contain, so that it "
                 "would tell the reader something new: ",
        "matters": "Is this about something a reader would really wonder about, such as a mystery, a danger, a person's motive or feelings, or an idea that is hard to accept, and not a small "
                   "detail or trivia: ",
        "known": "Does what_they_read already give a clear answer to this question: ",
    } | ({"comes_up": "Do the next_pages go on with what this question asks about, even if they don't settle it: ",
          "answered": "Do the next_pages give a clear answer to this question: "} if ahead else {})
    answers = await _ask(caller, "curiosity_check", {"what_they_read": read, **({"next_pages": ahead} if ahead else {})},
                         {f"{k}_{n}": {"type": "noul", "instructions": f"{text}{q}"} for n, q in enumerate(questions) for k, text in ask.items()})
    return [{k: float(answers[f"{k}_{n}"]["noul"]) if k in ask else 1.0 for k in ("ahead", "matters", "known", "comes_up", "answered")} for n in range(len(questions))]
