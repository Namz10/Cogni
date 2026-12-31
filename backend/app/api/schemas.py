"""Locked request and response contracts. Requests reject unknown fields."""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from typing import Annotated, Literal
from zoneinfo import available_timezones

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, model_validator

Lens = Literal["absorb", "hunt", "story"]
BookStatus = Literal["reading", "finished", "paused", "quit"]
SessionState = Literal["logged", "capturing", "retelling", "judging", "sealing", "sealed"]
Lang = Literal["en-IN", "hi-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN", "mr-IN", "od-IN", "pa-IN", "ta-IN", "te-IN"]
_TIMEZONES = frozenset(available_timezones())


def _known_timezone(v: str) -> str:
    if v not in _TIMEZONES:
        raise ValueError("unknown time zone")
    return v


TimeZone = Annotated[str, AfterValidator(_known_timezone)]
Line = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


def _same_name(v: object) -> object:
    """However a keyboard writes a name, it is the same one: spacing, small letters, and marks that can't be seen don't count."""
    if not isinstance(v, str):
        return v
    v = re.sub("[\u200b-\u200f\u2060\ufeff]", "", unicodedata.normalize("NFKC", v))
    return " ".join(v.split()).lower()


Handle = Annotated[str, BeforeValidator(_same_name), StringConstraints(pattern=r"^[\p{L}\p{M}\p{N}_. -]{2,30}$")]  # any script, spaces too
Password = Annotated[str, StringConstraints(min_length=8, max_length=200)]
Page = Annotated[int, Field(ge=1, le=20_000)]


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ErrorBody(BaseModel):
    code: str
    message: str
    retryable: bool


class ErrorResponse(BaseModel):
    error: ErrorBody


class RegisterIn(Request):
    handle: Handle
    password: Password
    tz: TimeZone = "Asia/Kolkata"
    speak_lang: Lang = "en-IN"


class LoginIn(Request):
    handle: Handle
    password: Annotated[str, StringConstraints(min_length=1, max_length=200)]


class KeepIn(Request):
    handle: Handle
    password: Password


class DemoIn(Request):
    tz: TimeZone = "Asia/Kolkata"
    speak_lang: Lang = "en-IN"


class MePatch(Request):
    tz: TimeZone | None = None
    day_cutoff_hours: Annotated[int, Field(ge=0, le=6)] | None = None
    speak_lang: Lang | None = None
    floor_pages: Annotated[int, Field(ge=1, le=500)] | None = None
    goal_pages: Annotated[int, Field(ge=1, le=500)] | None = None
    scheduler: Literal["fsrs", "ladder"] | None = None
    review_cap: Annotated[int, Field(ge=4, le=20)] | None = None


class Me(BaseModel):
    id: str
    handle: str
    tz: str
    speak_lang: Lang
    day_cutoff_hours: int
    floor_pages: int
    goal_pages: int
    scheduler: Literal["fsrs", "ladder"]
    review_cap: int
    is_demo: bool


class BookIn(Request):
    title: Line
    author: Line | None = None
    total_pages: Page | None = None
    book_lang: Lang = "en-IN"
    lens: Lens = "absorb"
    hunt_question: Line | None = None
    status: Literal["reading", "paused"] = "reading"  # paused: added only to ask about it, so it doesn't push aside what they are reading

    @model_validator(mode="after")
    def _hunt_needs_a_question(self) -> BookIn:
        if self.lens == "hunt" and not self.hunt_question:
            raise ValueError("hunt_question is required for the hunt lens")
        return self


class BookPatch(Request):
    title: Line | None = None
    author: Line | None = None
    total_pages: Page | None = None
    book_lang: Lang | None = None
    lens: Lens | None = None
    hunt_question: Line | None = None
    status: BookStatus | None = None


class Book(BaseModel):
    id: str
    title: str
    author: str | None
    total_pages: int | None
    book_lang: Lang
    lens: Lens
    hunt_question: str | None
    status: BookStatus
    created_at: datetime
    library_slug: str | None
    last_page: int | None


class SessionIn(Request):
    book_id: str
    page_from: Page
    page_to: Page
    lens: Lens | None = None
    hunt_question: Line | None = None

    @model_validator(mode="after")
    def _range(self) -> SessionIn:
        if self.page_to < self.page_from:
            raise ValueError("page_to must not be before page_from")
        if self.page_to - self.page_from >= 1000:
            raise ValueError("log at most 1000 pages at once")
        return self


class StreakOut(BaseModel):
    days: int
    rest_days: int
    pages_today: int
    floor_met: bool
    goal_met: bool
    rested: list[date]  # the latest days off that kept the streak


class SessionOut(BaseModel):
    id: str
    book_id: str
    state: SessionState
    page_from: int
    page_to: int
    pages_counted: int
    is_reread: bool
    lens: Lens
    hunt_question: str | None
    local_day: date
    streak: StreakOut


class DueIdeaOut(BaseModel):
    id: str
    book_id: str
    book_title: str
    cue: str


class DueAction(BaseModel):
    session_id: str
    book_id: str
    action_line: str
    local_day: date


class HeatDay(BaseModel):
    day: date
    pages: int


class OpenSession(BaseModel):
    id: str
    book_id: str
    page_from: int
    page_to: int
    local_day: date
    state: SessionState
    book_title: str
    step: Literal["tell", "told", "results", "kept"]
    declined: bool  # its check was opened, and then skipped


class Hook(BaseModel):
    """The question that waits at the place where the reader stopped."""

    book_id: str
    after_page: int
    n: int
    question: str
    pop: bool  # it hasn't been put in front of them yet
    guess: str | None


class Today(BaseModel):
    local_day: date
    streak: StreakOut
    floor_pages: int
    goal_pages: int
    active_book: Book | None
    next_page: int | None
    due_ideas: list[DueIdeaOut]
    due_actions: list[DueAction]
    heat: list[HeatDay]
    hook: Hook | None
    open_session: OpenSession | None
    unchecked: OpenSession | None  # the latest reading, when it could still be checked


class RetakeRequest(BaseModel):
    page_no: int
    reason: Literal["blurred", "dark", "cut_off", "no_text"]


class SessionStatus(BaseModel):
    state: SessionState
    step: Literal["idle", "reading_pages", "finding_ideas", "done", "no_source", "transcribing", "judging", "say_again", "no_verdicts", "sealed"]
    progress_msg: str
    ideas_count: int
    rejected_count: int
    retold: bool  # the reader has finished speaking
    clips: int  # audio pieces held until they are written down
    retake_request: RetakeRequest | None = None


Label = Literal["recalled", "partial", "contradicted", "absent", "unsure", "recalled_after_cue", "still_contradicted", "could_not_answer"]
Source = Literal["voice", "typed"]
Said = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=6000)]
Answer = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class RetellIn(Request):
    """Either typed text, or how many audio chunks were sent."""

    text: Said | None = None
    chunks: Annotated[int, Field(ge=1, le=12)] | None = None

    @model_validator(mode="after")
    def _one_of(self) -> RetellIn:
        if (self.text is None) == (self.chunks is None):
            raise ValueError("send text or chunks")
        return self


class TranscriptIn(Request):
    text: Said


class OverrideIn(Request):
    label: Literal["recalled", "partial", "contradicted", "absent"]
    note: Line | None = None


class CheckIn(Request):
    wanted: bool


class SealIn(Request):
    action_line: Line | None = None
    open_question: Line | None = None


class Heard(BaseModel):
    text: str
    lang: str | None


class Chapter(BaseModel):
    name: str
    sitting: int  # where it starts


class ChapterPlace(BaseModel):
    """Where a part sits in a long book. "Chapter 3, part 2 of 5" is kinder than "part 37 of 424"."""

    chapter: str | None
    chapter_part: int
    chapter_parts: int


class LibraryBook(BaseModel):
    slug: str
    title: str
    author: str
    year: int | None
    lang: Lang
    lens: Lens
    hook: str
    sittings: int
    words: int
    done: list[int]
    added: bool  # this reader asked for it by name
    next_sitting: int
    next_place: ChapterPlace | None


class Sitting(BaseModel):
    slug: str
    title: str
    author: str
    lang: Lang
    sitting: int
    sittings: int
    words: int
    page_from: int
    pages: list[list[str]]
    place: ChapterPlace | None
    chapters: list[Chapter]  # empty when the parts are all there is


class FindIn(Request):
    title: Line
    author: Line | None = None


class FoundBook(BaseModel):
    ref: str
    title: str
    author: str
    lang: Lang
    source: Literal["cogni", "gutenberg", "wikisource"]


class FoundBooks(BaseModel):
    matches: list[FoundBook]
    protected: bool  # we know the book, but it isn't free in India yet


class OpenIn(Request):
    ref: Annotated[str, StringConstraints(pattern=r"^[\w-]{1,80}$")]


class Place(BaseModel):
    """Where a session sits in a library book."""

    slug: str
    sitting: int
    sittings: int
    place: ChapterPlace | None


class Answered(BaseModel):
    question: str
    guess: str | None
    quote: str | None
    page_no: int | None
    still_open: bool  # the book answers it later


class Finished(BaseModel):
    days: int
    since: date
    ideas: int  # that they remembered


class AfterReading(BaseModel):
    id: str
    book_id: str
    book_title: str
    page_from: int
    page_to: int
    state: SessionState
    library: Place | None
    answered: Answered | None
    finished: Finished | None  # after the last part, if they have read them all
    skipped: bool  # they jumped ahead to this part, and may take it back


class ActionIn(Request):
    done: bool


class HookSeenIn(Request):
    after_page: Page
    n: Annotated[int, Field(ge=0, le=10)]
    guess: Line | None = None


class PresenceIn(Request):
    away: bool


class DeviceIn(Request):
    endpoint: Annotated[str, StringConstraints(min_length=10, max_length=1000)]
    p256dh: Annotated[str, StringConstraints(min_length=80, max_length=100)]
    auth: Annotated[str, StringConstraints(min_length=16, max_length=40)]


class DeviceOut(Request):
    endpoint: Annotated[str, StringConstraints(min_length=10, max_length=1000)]


class PushKey(BaseModel):
    key: str


class Spark(BaseModel):
    """A link to an idea kept from another book."""

    relation: Literal["agrees", "disagrees"]
    line: str
    text: str
    book_title: str


class ReportItem(BaseModel):
    verdict_id: str
    idea_id: str
    label: Label
    source: Literal["initial", "probe", "override"]
    excerpt: str | None
    note: str | None
    text: str
    text_local: str | None
    quote: str
    page_no: int
    core: bool


class Question(BaseModel):
    question: str
    answer: str | None


class Report(BaseModel):
    id: str
    state: SessionState
    book_id: str
    book_title: str
    page_from: int
    page_to: int
    logged_pages: int
    verified_pages: int
    hunt_question: str | None
    transcript: str | None
    items: list[ReportItem]
    questions: list[Question]
    takeaway: str | None  # the sentence a check ended with until 29 December 2026
    action_line: str | None
    open_question: str | None
    spark: Spark | None
    library: Place | None


class TraceStep(BaseModel):
    agent: str
    step: int
    tool: str | None
    summary: str | None


class TraceCall(BaseModel):
    purpose: str
    product: str
    calls: int
    est_inr: float
    median_ms: int | None


class TraceVerdict(BaseModel):
    text: str
    label: Label
    source: str
    probabilities: dict[str, float] | None
    threshold: float | None


class TraceOut(BaseModel):
    steps: list[TraceStep]
    calls: list[TraceCall]
    total_inr: float
    rejected_count: int
    keyterms: list[str]
    verdicts: list[TraceVerdict]


class DueReview(BaseModel):
    idea_id: str
    book_id: str
    book_title: str
    origin: Literal["page", "own_words"]
    form: Literal["what", "why", "example", "use"]
    question: str


class ReviewIn(Request):
    """An answer to check, the reader's own rating, or neither to see the idea and rate it."""

    text: Answer | None = None
    self_rating: Literal["forgot", "partly", "kept"] | None = None


class Reviewed(BaseModel):
    label: Label | None
    needs_self_rating: bool
    next_due_at: datetime | None
    text: str
    text_local: str | None
    quote: str | None
    page_no: int | None
    origin: Literal["page", "own_words"]
    book_title: str


class VaultIdea(BaseModel):
    id: str
    book_id: str
    book_title: str
    text: str
    text_local: str | None
    quote: str | None
    page_no: int | None
    origin: Literal["page", "own_words"]
    importance: int
    cue: str
    in_queue: bool
    due_at: datetime | None
    last_label: Label | None
    local_day: date


class IdeaPatch(Request):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=300)] | None = None
    in_queue: bool | None = None


class TalkIn(Request):
    """A book from the shelf, or the title of any other."""
    book_id: Annotated[str, StringConstraints(max_length=64)] | None = None
    title: Line | None = None

    @model_validator(mode="after")
    def _one_of_them(self) -> TalkIn:
        if (self.book_id is None) == (self.title is None):
            raise ValueError("send a book_id or a title")
        return self


class TalkTurnIn(Request):
    n: Annotated[int, Field(ge=0, le=100_000)]
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class TalkTurn(BaseModel):
    n: int
    said: str
    reply: str | None  # None when Axo couldn't answer. Send the turn again


class Talk(BaseModel):
    id: str
    title: str
    book_id: str | None
    updated_at: datetime
    turns: list[TalkTurn]


class TalkLine(BaseModel):
    id: str
    title: str
    book_id: str | None
    updated_at: datetime
    turns: int
    last_said: str


Spot = Annotated[list[Annotated[int, Field(ge=0, le=5_000)]], Field(min_length=2, max_length=2)]  # the page and paragraph


class DoubtIn(Request):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=800)]
    sitting: Annotated[int, Field(ge=1, le=20_000)] | None = None  # the part that is open, when asking while reading
    spot: Spot | None = None  # what was tapped, or is in the middle of the screen
    read_to: Spot | None = None  # the last one on the screen, so what they have in front of them isn't called unknown
    words: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4_000)] | None = None  # the word or line that was picked. Without it, the whole paragraph

    @model_validator(mode="after")
    def _spot_needs_a_part(self) -> DoubtIn:
        if self.spot is not None and self.sitting is None:
            raise ValueError("spot needs a sitting")
        if self.words is not None and self.spot is None:
            raise ValueError("words need a spot")
        return self


class Doubt(BaseModel):
    id: str
    book_id: str
    question: str
    words: str | None  # what was picked on the page
    answer: str
    found: bool  # false for a fixed reply: nothing on the pages answers it
    quote: str | None
    page_no: int | None
    sitting: int | None
    created_at: datetime


class DoubtRoom(BaseModel):
    book: Book
    parts_read: int  # of a book that is read here
    pages: list[int]  # of the reader's own book, ready to ask about
    reading: int  # pages still being read
    unreadable: list[int]
    doubts: list[Doubt]


class Spoken(BaseModel):
    text: str  # empty when there were no words
