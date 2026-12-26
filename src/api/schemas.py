"""Pydantic request/response models of the HTTP API (`src/api/`)."""

from __future__ import annotations

from datetime import datetime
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
