"""Pydantic request/response models of the HTTP API (`src/api/`)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class ConversationSummaryOut(BaseModel):
    conversation_id: int
    created_at: datetime
    title: str | None
    first_query: str | None


class ConversationListResponse(BaseModel):
    conversations: list[ConversationSummaryOut]


class RenameConversationRequest(BaseModel):
    title: str = Field(min_length=1)


class TracePassage(BaseModel):
    """The reference of a passage; `pages` is null when the index does not give it."""

    work_id: str
    work_title: str
    work_year: int | None
    text_title: str | None
    text_year: int | None
    pages: str | None


class TraceResponse(BaseModel):
    """`trace` is the stored file, unchanged: a field it lacks was not recorded. `computed` is what
    the API works out for the display (`src/trace/view.py`)."""

    trace: dict
    computed: dict
    passages: dict[str, TracePassage]
    works: dict[str, str]
    passages_available: bool


class PassageMark(BaseModel):
    kind: Literal["answer", "inquiry"]
    start: int
    end: int


class TracePassageText(BaseModel):
    passage_id: str
    text: str
    marks: list[PassageMark]


class LexicalAnalysis(BaseModel):
    """An analysis the reader asked for; the agent of the inquiry did not see it."""

    tool: str
    arguments: dict
    result: dict
    passages: dict[str, TracePassage] = Field(
        default={}, description="References of the passages the result points to"
    )


class DayActivity(BaseModel):
    """A day of this computer's clock. `messages` are those of the user."""

    day: date
    conversations: int = 0
    messages: int = 0
    inquiries: int = 0


class WorkUse(BaseModel):
    """Passages of one work, each counted once per inquiry. `passages` is what the work holds, null
    when the prepared corpus is not there to be counted. `read`: the text was given to the agent, by
    a search or on its own; `opened` (`read_span`) and `cited` are among them."""

    work_id: str
    title: str
    year: int
    passages: int | None
    read: int = 0
    opened: int = 0
    cited: int = 0


class ToolUse(BaseModel):
    """`median_ms` and `p95_ms` are over the `timed` calls: those that answered and kept their
    duration. No `p95_ms` under 20 of them."""

    tool: str
    calls: int
    failed: int
    timed: int
    median_ms: float | None
    p95_ms: float | None


class TreeShape(BaseModel):
    questions: int = Field(description="Without the question of the user")
    depth: int


class Trees(BaseModel):
    shapes: list[TreeShape] = Field(description="Inquiries with at least one sub-question")
    types: dict[int, int]
    untyped: int
    counter_checks: int
    trees_with_counter_check: int
    starts: dict[Literal["passage", "result", "conclusion"], int]
    starts_unrecorded: int
    verdicts: dict[Literal["confirmed", "partly", "refuted", "open"], int]
    verdicts_unrecorded: int = Field(description="Hypotheses with no verdict")


class AnswerUse(BaseModel):
    """One answer of the user's Claude Code in the chat: a cost or a time not kept is null."""

    conversation_id: int
    at: datetime
    inquiry: bool
    status: Literal["complete", "stopped", "interrupted", "failed", "running"]
    problem: str | None
    cost: float | None
    seconds: int | None


class Outcomes(BaseModel):
    """How the inquiries ended. `unfinished`: the trace is not closed, and nothing says why."""

    finished: int = 0
    interrupted: int = 0
    failed: int = 0
    running: int = 0
    unfinished: int = 0


class MonitoringResponse(BaseModel):
    """The use of the tool on this computer, read from the conversations and the traces."""

    today: date
    first_day: date | None = Field(description="Of all that is kept, whatever the period asked")
    activity: list[DayActivity] = Field(description="Only the days when something happened")
    inquiries: int = Field(description="Those of the conversations kept, replays left out")
    inquiries_with_citations: int = Field(description="Whose trace keeps the citations")
    unreadable_traces: int
    works: list[WorkUse]
    tools: list[ToolUse]
    trees: Trees
    answers: list[AnswerUse]
    replays: int = Field(description="Recorded sessions played again, left out of `answers`")
    outcomes: Outcomes
