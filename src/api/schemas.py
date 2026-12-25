"""Pydantic request/response models for the HTTP API (src/api/main.py).

`ChunkInput` rebuilds a persisted turn's chunk content (re-fetched from
Qdrant, `src/api/converters.py:fetch_chunk_input`) plus its stored
retrieval `score`. `ConfidencePreviewChunk` is the lean shape
/confidence-preview needs: chunk_id plus the rerank score already in a
prior /retrieve response, called once per chunk-rail include/exclude toggle.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from src.retrieval.confidence import RetrievalConfidenceTier

# Was 10 (hybrid_search's own default); lowered to 3 when the chunks went
# straight into a local judge's context window. Kept until the evaluation
# baseline (ms-phase1-eval-baseline) picks the value.
DEFAULT_TOP_K = 3


class PageRef(BaseModel):
    number: int | None = None
    display: str = ""


class ChunkInput(BaseModel):
    """A persisted turn's chunk, rebuilt from its current Qdrant payload and
    its stored retrieval `score`."""

    chunk_id: str = Field(min_length=1)
    text: str = Field(min_length=1)
    work_id: str = ""
    section_path: str = ""
    paragraph_ids: list[str] = Field(default_factory=list)
    page_start: PageRef = Field(default_factory=PageRef)
    page_end: PageRef = Field(default_factory=PageRef)
    score: float | None = None


class ChunkResult(BaseModel):
    """Mirrors `src.ingestion.models.Chunk`'s payload shape plus the
    fused (RRF) or reranked cross-encoder score, whichever this chunk
    carries coming out of /retrieve."""

    chunk_id: str
    work_id: str
    section_path: str
    paragraph_ids: list[str]
    page_start: PageRef
    page_end: PageRef
    text: str
    score: float


class ChunkNeighborSummary(BaseModel):
    """One resolved neighbor for GET /chunks/{chunk_id}/neighbors
    (docs/legacy/ROADMAP.md, Sprint 12 `feat/chunk-neighbor-expansion`). Unlike
    `ChunkResult`, this has no `score`, since a textual neighbor was never
    retrieved/ranked — it's resolved by adjacency, not relevance."""

    chunk_id: str
    work_id: str
    section_id: str
    section_path: str
    paragraph_ids: list[str]
    page_start: PageRef
    page_end: PageRef
    text: str


class ChunkNeighborsResponse(BaseModel):
    """Response for GET /chunks/{chunk_id}/neighbors. `None` for a
    direction means that direction has no neighbor to offer — either the
    adjacent paragraph doesn't exist at all (start/end of the work) or it
    exists but falls in a different section (the section-boundary rule:
    a neighbor is only offered within the same Section.section_id,
    Sprint 1 — explicitly decided, not inferred)."""

    previous: ChunkNeighborSummary | None = None
    next: ChunkNeighborSummary | None = None


class DateRange(BaseModel):
    """docs/legacy/ROADMAP.md, Sprint 11 retrieval filtering. `mode` defaults to
    `"publication"` (the parent work's own publication year,
    `src.works.WORKS` — identical for all 8 works, including 1919_ES/
    1934_PM's own anthology year, not any individual text's) so an existing
    caller that never sets `date_range` at all sees unaffected behavior, and
    one that sets it without an explicit `mode` gets the cheap, exact,
    native-Qdrant-filter path. `"text"` mode is meaningful only for
    1919_ES and 1934_PM's individually-dated anthology texts
    (`src.works.TEXTS`, `resolve_paragraph_metadata`) — for the other 6
    works it behaves identically to `"publication"` mode, since they have no
    individual-text date to differ on. See `src/retrieval/filtering.py` for
    the full semantics and how "text" mode's post-retrieval filtering avoids
    losing recall."""

    start: int
    end: int
    mode: Literal["publication", "text"] = "publication"

    @model_validator(mode="after")
    def _validate_range(self) -> DateRange:
        if self.start > self.end:
            raise ValueError("date_range.start must be <= date_range.end")
        return self


class RetrieveRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=DEFAULT_TOP_K, gt=0)
    # None starts a brand-new conversation (and its first turn); given, must
    # name an existing conversation (404 if unknown) — docs/legacy/ROADMAP.md,
    # Sprint 10 turn-lifecycle fix.
    conversation_id: int | None = None
    # docs/legacy/ROADMAP.md, Sprint 11: both filters combine as an intersection —
    # a chunk must match an allowed work_id (if given) *and* an allowed date
    # range (if given). Both default to None/absent, matching pre-Sprint-11
    # unfiltered behavior exactly.
    work_ids: list[str] | None = None
    date_range: DateRange | None = None


class RetrieveResponse(BaseModel):
    """`turn_id`/`conversation_id`: submitting a query creates its turn and
    persists the retrieved chunk set against it."""

    turn_id: int
    conversation_id: int
    chunks: list[ChunkResult]
    # Echoes exactly what was persisted against this turn (Sprint 12 filter
    # UI) — None means no filter was applied, mirroring RetrieveRequest's
    # own omitted-parameter contract. The frontend already knows this
    # synchronously from the request it just built, so this isn't needed
    # for the live-session display; it's what GET /turns/{id} reads back
    # for a reloaded page instead (docs/legacy/frontend.md).
    work_ids: list[str] | None = None
    date_range: DateRange | None = None


class ConfidencePreviewChunk(BaseModel):
    """The lean shape /confidence-preview needs — chunk_id plus the
    reranking score already sitting in a prior /retrieve response's
    `ChunkResult.score`, not the full `ChunkInput` (text, work_id, ...).
    Called once per include/exclude toggle in the chunk rail (debounced
    client-side), so the request body is kept as small as the signal
    actually requires."""

    chunk_id: str = Field(min_length=1)
    score: float | None = None


class ConfidencePreviewRequest(BaseModel):
    chunks: list[ConfidencePreviewChunk] = Field(min_length=1)


class ConfidencePreviewResponse(BaseModel):
    retrieval_confidence_tier: RetrievalConfidenceTier


class SetChunkIdsRequest(BaseModel):
    """Shared body shape for `POST /turns/{id}/included-chunks` and
    `POST /turns/{id}/neighbor-chunks` (docs/legacy/ROADMAP.md, chunk-neighbor-
    persistence fix) — both replace a turn's chunk_id set wholesale, so one
    request/response pair serves both rather than two near-identical
    copies."""

    chunk_ids: list[str] = Field(default_factory=list)


class SetChunkIdsResponse(BaseModel):
    chunk_ids: list[str]


# --- GET /turns/{id}, GET /conversations/{id} -------------------------------
#
# Assembled from persisted state (src/api/persistence.py), so a reloaded page
# can recover a turn even if the live session that produced it is gone.
# Chunk *content* is the one exception: `GET /turns/{id}` re-fetches it live from Qdrant by chunk_id
# (`src/api/converters.py:fetch_chunk_input`) since `retrieved_chunks`
# (src/api/models.py) stores only chunk_id/rank/score, never text — see that
# module's docstring for the accepted snapshot limitation this leaves (a
# reindexed/deleted chunk_id comes back empty rather than raising).


class RetrievedChunkOut(BaseModel):
    chunk_id: str
    rank: int
    score: float
    text: str
    work_id: str
    section_path: str
    paragraph_ids: list[str]
    page_start: PageRef
    page_end: PageRef


class TurnDetailResponse(BaseModel):
    turn_id: int
    conversation_id: int
    query: str
    created_at: datetime
    retrieved_chunks: list[RetrievedChunkOut]
    # Same persisted filter as RetrieveResponse's, read back here so a
    # reloaded page can reconstruct it (Sprint 12 filter UI,
    # docs/legacy/frontend.md) — None means no filter was applied.
    work_ids: list[str] | None = None
    date_range: DateRange | None = None
    # Chunk-neighbor-persistence fix (docs/legacy/ROADMAP.md): the turn's
    # currently-included subset of `retrieved_chunks` (None = never
    # customized, client applies its own top-N default) and its manually-
    # included neighbor chunks, fully resolved (like `retrieved_chunks`,
    # live from Qdrant by chunk_id — a chunk_id no longer indexed is simply
    # dropped rather than fabricated, `converters.fetch_chunk_summary`).
    # Together these let a reloaded page restore the exact chunk rail state
    # a prior session left, instead of resetting to defaults and losing
    # neighbor-origin chunks entirely (frontend/src/state/turnUi.tsx).
    included_chunk_ids: list[str] | None = None
    neighbor_chunks: list[ChunkNeighborSummary] = []


class ConversationTurnOut(BaseModel):
    turn_id: int
    query: str
    created_at: datetime


class ConversationDetailResponse(BaseModel):
    conversation_id: int
    turns: list[ConversationTurnOut]


# --- Sprint 8 (frontend) additions: list / rename / delete conversations ---
# Needed by the sidebar (docs/legacy/ROADMAP.md, Screen 2) and the landing page's
# "last conversation" lookup — Sprint 7 only shipped lookup-by-id.


class ConversationSummaryOut(BaseModel):
    conversation_id: int
    created_at: datetime
    title: str | None
    first_query: str | None
    # A conversation with an agent, or a search without one (`/retrieve`)
    kind: Literal["chat", "search"]


class ConversationListResponse(BaseModel):
    conversations: list[ConversationSummaryOut]


class RenameConversationRequest(BaseModel):
    title: str = Field(min_length=1)


class TraceHeading(BaseModel):
    """One line of the list of inquiries. `format` is null for a trace older than format 2."""

    trace_id: str
    question: str
    created: str
    agent: str | None
    format: int | None
    state: Literal["answered", "closed", "unfinished"]
    questions: int
    calls: int


class TraceListResponse(BaseModel):
    traces: list[TraceHeading]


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
