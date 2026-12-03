"""Pydantic request/response models for the Sprint 7 API (docs/legacy/ROADMAP.md).

`ChunkInput` is still how a caller resends chunk content into /generate,
/evaluate, and /judge-chunk (each call still carries its own chunk data in
the request body — /evaluate's chunks now come from the DB instead, see
below). See src/api/main.py's module docstring for the persistence model
this sprint (feat/api-persistence) adds on top of Sprint 7a's four
endpoints.

`ChunkInput` mirrors `ChunkResult` (both shaped after
`src.ingestion.models.Chunk`) plus an optional `score` — the fused/reranked
score a prior /retrieve call attached to that chunk. When present, it's
threaded back into a `RerankedChunk` (src/api/converters.py) so
`retrieval_confidence_tier` (src/generation/signals.py) reflects the real
retrieval signal instead of falling back to its "insufficient data" default.

`ConfidencePreviewChunk` is the same idea, pared down further: /confidence-
preview only needs chunk_id + score to compute a tier, not a full chunk's
text/work_id/section_path, since it's called once per chunk-rail
include/exclude toggle (docs/legacy/ROADMAP.md, the retrieval-confidence-split
correction).
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from src.generation.chunk_judge import CHUNK_JUDGE_MODEL
from src.generation.chunk_judgment import ChunkJudgment
from src.generation.generate import DEFAULT_MODEL
from src.generation.signals import RetrievalConfidenceTier

# Was 10, mirroring src.retrieval.hybrid.hybrid_search's own `limit: int =
# 10` default (also the default used by scripts/query_retrieval.py and
# scripts/query_hybrid_retrieval.py). Lowered to 3: `/generate` and
# `/evaluate` both operate on however many chunks `/retrieve` handed back
# (neither has its own independent cap), so the old default of 10 chunks
# flowed straight into the faithfulness judge's prompt — reliably
# overflowing its context window (`JUDGE_NUM_CTX`,
# src/generation/faithfulness.py) and making `/evaluate` fail with an
# unhandled 500 on every turn that kept most of its retrieved chunks.
# Retrieval candidate breadth for reranking is unaffected — this only trims
# the final `[:top_k]` slice returned to the client (src/api/main.py's
# `retrieve`), not the `DEFAULT_RERANK_CANDIDATES` pool reranked over.
DEFAULT_TOP_K = 3


class PageRef(BaseModel):
    number: int | None = None
    display: str = ""


class ChunkInput(BaseModel):
    """What a caller sends back into /generate, /evaluate, or /judge-chunk —
    typically the (possibly user-curated) `ChunkResult` output of a prior
    /retrieve call, resent verbatim. Only `chunk_id` and `text` are required;
    the rest default to empty so a hand-built minimal chunk still works, but
    `work_id`/`section_path`/`page_start`/`page_end` are what
    `generate_from_chunks`' prompt (src/generation/prompt.py) actually
    renders per chunk, so a real /retrieve chunk should be passed through in
    full."""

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
    """`turn_id`/`conversation_id` (docs/legacy/ROADMAP.md, Sprint 10 turn-lifecycle
    fix): submitting a query creates its turn — and persists the retrieved
    chunk set against it — immediately, before any generation happens.
    `/generate` (now a separate, manually-triggered call, see
    `GenerateRequest`) attaches to this `turn_id` rather than creating a new
    one."""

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


class GenerateRequest(BaseModel):
    """`turn_id` is required (docs/legacy/ROADMAP.md, Sprint 10 turn-lifecycle fix):
    `/retrieve` always creates the turn first (`RetrieveResponse.turn_id`),
    so `/generate` — whether this is the turn's first, manually-triggered
    generation or a later regeneration — only ever attaches to an existing
    turn (404 if unknown); it never creates one itself. `query` is not
    resent here either: it is read back from the persisted turn
    (`turn.query`) instead, the same "server-side value, not a
    client-resubmitted one" trust boundary already applied to `/evaluate`'s
    `(query, chunks, answer)`."""

    turn_id: int
    chunks: list[ChunkInput] = Field(min_length=1)
    model: str = DEFAULT_MODEL
    # `None` (omitted, or explicit `null`) -> the server auto-loads this
    # turn's persisted chunk_judgments as the default (a plain "regenerate"
    # click works without resending every judgment already made). Any
    # explicit dict, including `{}`, is used as-is and overrides the
    # persisted default (docs/legacy/ROADMAP.md).
    chunk_judgments: dict[str, ChunkJudgment] | None = None


class GenerateResponse(BaseModel):
    answer: str
    model_used: str
    generation_id: int
    turn_id: int
    conversation_id: int


class EvaluateRequest(BaseModel):
    generation_id: int


class ClaimVerdictOut(BaseModel):
    statement: str
    # `supported`/`reason` are None when the judge's verdict for this claim
    # couldn't be parsed — not evaluated (src/generation/faithfulness.py).
    supported: bool | None
    reason: str | None
    # `SegmentOut.id` of the answer segment this claim was drawn from
    # (src/generation/faithfulness.py). Defaulted, not required: evaluations
    # persisted before segments existed (`evaluations.faithfulness_annotations`,
    # src/api/models.py) carry a since-dropped `quote` field instead, and
    # still deserialize via `_evaluation_row_to_response`.
    segment_id: int | None = None


class SegmentOut(BaseModel):
    """Mirrors src.generation.segmentation.Segment: one sentence of the
    answer, `start`/`end` being character offsets into it."""

    id: int
    text: str
    start: int
    end: int


class TitleYearMismatchOut(BaseModel):
    """Mirrors src.generation.guardrail.TitleYearMismatch."""

    title: str
    work_id: str
    correct_year: int
    claimed_years: list[int]


class StructuralCheckOut(BaseModel):
    citations: list[str]
    unknown_citations: list[str]
    has_citation: bool
    # Quoted work titles the answer names that don't match any of the
    # corpus's 8 real works (src/generation/guardrail.py, Sprint 10).
    # Defaulted, not required: evaluations persisted before this field
    # existed (`evaluations.structural_flags`, src/api/models.py) still
    # deserialize via `_evaluation_row_to_response` without it.
    fabricated_titles: list[str] = []
    # A real, known title paired with the wrong publication year
    # (src/generation/guardrail.py's check_title_year_mismatch,
    # fix/title-year-grounding). Defaulted for the same reason as
    # fabricated_titles above.
    title_year_mismatches: list[TitleYearMismatchOut] = []
    passed: bool


class FaithfulnessOut(BaseModel):
    # None when the answer yielded no claims (RAGAS's own NaN case,
    # src/generation/faithfulness.py) — NaN is not valid JSON, so it is
    # normalized to null before this model is built (src/api/main.py).
    score: float | None
    model: str
    claims: list[ClaimVerdictOut]
    # Every segment of the answer, including those no claim was drawn from
    # (shown as neutral). Defaulted for the same reason as
    # `ClaimVerdictOut.segment_id`.
    segments: list[SegmentOut] = []


class EvaluateResponse(BaseModel):
    """No `retrieval_confidence_tier` field (docs/legacy/ROADMAP.md, the
    retrieval-confidence-split correction): the tier is already shown to the
    user pre-generation via `/confidence-preview`, computed server-side at
    `/generate` time and persisted on the `generations` row
    (`src/api/models.py`) — `/evaluate` looks that value up internally
    (`generation.retrieval_confidence_tier`) purely to gate
    `should_auto_expand`, and does not re-surface it here."""

    structural: StructuralCheckOut
    faithfulness: FaithfulnessOut
    should_auto_expand: bool


class JudgeChunkRequest(BaseModel):
    query: str = Field(min_length=1)
    chunk: ChunkInput
    turn_id: int
    model: str = CHUNK_JUDGE_MODEL


class JudgeChunkResponse(BaseModel):
    label: str
    justification: str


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
# Assembled from persisted state (src/api/persistence.py) — turn/generation/
# evaluation/chunk_judgment rows never depend on Qdrant or an LLM, so a
# reloaded page can recover a turn's final badge state (should_auto_expand,
# faithfulness annotations) even if the live session that produced it, or
# the retrieval/generation stack itself, is gone (docs/legacy/ROADMAP.md, Sprint 6's
# flagged risk this resolves). Chunk *content* is the one exception: like
# `/evaluate`, `GET /turns/{id}` re-fetches it live from Qdrant by chunk_id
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


class GenerationOut(BaseModel):
    generation_id: int
    model: str
    chunk_ids: list[str]
    answer: str
    chunk_judgments_used: dict[str, ChunkJudgment] | None
    created_at: datetime
    evaluation: EvaluateResponse | None


class TurnDetailResponse(BaseModel):
    turn_id: int
    conversation_id: int
    query: str
    created_at: datetime
    retrieved_chunks: list[RetrievedChunkOut]
    generations: list[GenerationOut]
    chunk_judgments: dict[str, ChunkJudgment]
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


class ConversationListResponse(BaseModel):
    conversations: list[ConversationSummaryOut]


class RenameConversationRequest(BaseModel):
    title: str = Field(min_length=1)
