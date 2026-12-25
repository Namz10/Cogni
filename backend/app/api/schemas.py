"""Locked request and response contracts. Requests reject unknown fields."""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Literal
from zoneinfo import available_timezones

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, model_validator

Lens = Literal["absorb", "hunt", "story"]
BookStatus = Literal["reading", "finished", "paused", "quit"]
SessionState = Literal["logged", "capturing", "retelling", "judging", "probing", "sealing", "sealed"]
Lang = Literal["en-IN", "hi-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN", "mr-IN", "od-IN", "pa-IN", "ta-IN", "te-IN"]
_TIMEZONES = frozenset(available_timezones())


def _known_timezone(v: str) -> str:
    if v not in _TIMEZONES:
        raise ValueError("unknown time zone")
    return v


TimeZone = Annotated[str, AfterValidator(_known_timezone)]
Line = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Handle = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[A-Za-z0-9_.-]{3,30}$")]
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


class DemoIn(Request):
    tz: TimeZone = "Asia/Kolkata"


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
    cue: str


class DueAction(BaseModel):
    session_id: str
    book_id: str
    action_line: str
    local_day: date


class HeatDay(BaseModel):
    day: date
    pages: int


class Previously(BaseModel):
    text: str
    open_question: str | None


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
    previously: Previously | None


class RetakeRequest(BaseModel):
    page_no: int
    reason: Literal["blurred", "dark", "cut_off", "no_text"]


class CaptureStatus(BaseModel):
    state: SessionState
    step: Literal["idle", "reading_pages", "finding_ideas", "done", "no_source"]
    progress_msg: str
    ideas_count: int
    rejected_count: int
    retake_request: RetakeRequest | None = None
