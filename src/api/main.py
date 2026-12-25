"""HTTP API over the retrieval engine: `/retrieve` (hybrid search plus
reranking), `/confidence-preview`, chunk neighbors, and the persisted
conversation/turn history (SQLite via SQLModel, `src/api/models.py`,
`src/api/db.py`, through `src/api/persistence.py`'s helpers). No LLM call:
answers come from an agent using the retrieval tools (dec-agent-generation).

`/retrieve` creates the turn (and a new conversation when `conversation_id`
is absent) and persists the retrieved chunk set against it. `GET
/turns/{id}` reassembles a turn from persisted rows, re-fetching chunk
content live from Qdrant by chunk_id. Unknown `turn_id`/`conversation_id`
surface as 404s from `src/api/persistence.py`.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session

from src.api import persistence
from src.api.agent import ClaudeCode
from src.api.chat import end_run
from src.api.chat import router as chat_router
from src.api.converters import (
    confidence_preview_chunk_to_selected_chunk,
    fetch_chunk_input,
    fetch_chunk_summary,
    selected_chunk_to_result,
)
from src.api.db import get_session
from src.api.dependencies import (
    get_dense_embedder,
    get_qdrant_client,
    get_reranker,
    get_sparse_embedder,
)
from src.api.guard import sweep
from src.api.lexicon import router as lexicon_router
from src.api.models import Conversation
from src.api.schemas import (
    ChunkNeighborsResponse,
    ChunkNeighborSummary,
    ConfidencePreviewRequest,
    ConfidencePreviewResponse,
    ConversationDetailResponse,
    ConversationListResponse,
    ConversationSummaryOut,
    ConversationTurnOut,
    PageRef,
    RenameConversationRequest,
    RetrievedChunkOut,
    RetrieveRequest,
    RetrieveResponse,
    SetChunkIdsRequest,
    SetChunkIdsResponse,
    TurnDetailResponse,
)
from src.api.traces import router as traces_router
from src.ids import parse_passage_id, passage_id
from src.paragraph_chunk_map import resolve_chunk_ids
from src.retrieval.confidence import retrieval_confidence_tier
from src.retrieval.filtering import DateRangeFilter, filtered_hybrid_search
from src.retrieval.reranking import DEFAULT_RERANK_CANDIDATES, rerank

# Sprint 8's frontend (a separate, later branch, docs/legacy/ROADMAP.md) is a Vite
# dev server on this default port. Always allowed, regardless of
# CORS_ORIGINS below, so a locally-run `npm run dev` keeps working against
# either a host-native or a dockerized api.
FRONTEND_DEV_ORIGIN = "http://localhost:5173"

# Sprint 9 (docs/legacy/ROADMAP.md): the dockerized frontend is a separate origin
# (nginx on its own mapped port, e.g. http://localhost:3000) the browser
# actually loads the app from -- not a container-to-container address, and
# not knowable at import time the way FRONTEND_DEV_ORIGIN is, since the
# host port is a docker-compose.yml choice. Comma-separated, additive to
# FRONTEND_DEV_ORIGIN.
_EXTRA_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()]


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    sweep(ClaudeCode().home)  # an inquiry whose server and guard were both killed
    yield


app = FastAPI(title="bergson-rag API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_DEV_ORIGIN, *_EXTRA_ORIGINS],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(traces_router)
app.include_router(lexicon_router)
app.include_router(chat_router)


@app.post("/retrieve", response_model=RetrieveResponse)
def retrieve(body: RetrieveRequest, session: Session = Depends(get_session)) -> RetrieveResponse:
    """Hybrid retrieval + reranking, as-is (src/retrieval/hybrid.py,
    src/retrieval/reranking.py) — no new retrieval logic — plus turn
    creation (docs/legacy/ROADMAP.md, Sprint 10 turn-lifecycle fix): submitting a
    query creates its turn immediately, with the retrieved chunk set
    persisted against it. `conversation_id`
    absent also creates a new conversation; given, it must already exist
    (404 if unknown, `persistence.create_turn`) — checked first, before
    paying for retrieval, so a bad `conversation_id` fails fast.

    `work_ids`/`date_range` (docs/legacy/ROADMAP.md, Sprint 11) are applied inside
    `filtered_hybrid_search` (src/retrieval/filtering.py), *before*
    reranking — the same candidate-selection stage a plain `hybrid_search`
    call runs at, so filtering here costs no recall relative to an
    unfiltered call; `rerank` and the `[: body.top_k]` slice below are
    unchanged either way."""
    turn = persistence.create_turn(
        session,
        body.conversation_id,
        body.query,
        work_ids=body.work_ids,
        date_range=body.date_range.model_dump() if body.date_range is not None else None,
    )

    client = get_qdrant_client()
    candidate_limit = max(body.top_k, DEFAULT_RERANK_CANDIDATES)
    date_range = (
        DateRangeFilter(
            start=body.date_range.start, end=body.date_range.end, mode=body.date_range.mode
        )
        if body.date_range is not None
        else None
    )
    candidates = filtered_hybrid_search(
        client,
        body.query,
        dense_embedder=get_dense_embedder(),
        sparse_embedder=get_sparse_embedder(),
        limit=candidate_limit,
        work_ids=body.work_ids,
        date_range=date_range,
    )
    reranked = rerank(body.query, candidates, get_reranker())[: body.top_k]
    chunk_results = [selected_chunk_to_result(c) for c in reranked]

    persistence.save_retrieved_chunks(session, turn.id, chunk_results)

    return RetrieveResponse(
        turn_id=turn.id,
        conversation_id=turn.conversation_id,
        chunks=chunk_results,
        work_ids=body.work_ids,
        date_range=body.date_range,
    )


@app.post("/confidence-preview", response_model=ConfidencePreviewResponse)
def confidence_preview(body: ConfidencePreviewRequest) -> ConfidencePreviewResponse:
    """Retrieval-confidence tier for the chunk-rail gauge, over whichever
    chunks the client currently has included in the rail
    (`src.retrieval.confidence`). No persistence: a stateless preview,
    called live on every include/exclude toggle, not tied to any turn."""
    chunks = [confidence_preview_chunk_to_selected_chunk(c) for c in body.chunks]
    return ConfidencePreviewResponse(retrieval_confidence_tier=retrieval_confidence_tier(chunks))


@app.post("/turns/{turn_id}/included-chunks", response_model=SetChunkIdsResponse)
def set_included_chunks(
    turn_id: int, body: SetChunkIdsRequest, session: Session = Depends(get_session)
) -> SetChunkIdsResponse:
    """Persists the chunk rail's current included subset of `turn_id`'s
    retrieved chunks (docs/legacy/ROADMAP.md, chunk-neighbor-persistence fix) —
    replaces wholesale, mirroring `save_retrieved_chunks`'s own "client
    sends its full current set" contract, not an incremental toggle. 404s
    if `turn_id` is unknown. Called on every include/exclude change
    (`frontend/src/components/ChunkRail.tsx`, debounced), so a reload
    restores the exact rail state a prior session left instead of resetting to the top-N default."""
    persistence.set_included_chunk_ids(session, turn_id, body.chunk_ids)
    return SetChunkIdsResponse(chunk_ids=body.chunk_ids)


@app.post("/turns/{turn_id}/neighbor-chunks", response_model=SetChunkIdsResponse)
def set_neighbor_chunks(
    turn_id: int, body: SetChunkIdsRequest, session: Session = Depends(get_session)
) -> SetChunkIdsResponse:
    """Persists `turn_id`'s currently manually-included neighbor chunks
    (docs/legacy/ROADMAP.md, chunk-neighbor-persistence fix) — replaces wholesale,
    same contract as `set_included_chunks` above. 404s if `turn_id` is
    unknown. Without this, `state/turnUi.tsx`'s `neighbors` map was
    client-only: a reload lost which neighbor chunks were included."""
    persistence.set_neighbor_chunk_ids(session, turn_id, body.chunk_ids)
    return SetChunkIdsResponse(chunk_ids=body.chunk_ids)


@app.get("/chunks/{chunk_id}/neighbors", response_model=ChunkNeighborsResponse)
def get_chunk_neighbors(chunk_id: str) -> ChunkNeighborsResponse:
    """Textual-position neighbors for the Screen 4 filmstrip (docs/legacy/ROADMAP.md,
    Sprint 12 `feat/chunk-neighbor-expansion`) — not anchored to any turn, so
    no `turn_id`/session dependency: any real `chunk_id` can be queried.

    **Known simplification**: resolves `chunk_id` -> its one `paragraph_id`
    and looks up `paragraph_id - 1`/`+ 1` directly, relying on production's
    current 1-paragraph-per-chunk scheme (`src/ingestion/chunking.py`) — a
    chunk here is assumed to have exactly one `paragraph_ids` entry. If
    chunking ever groups multiple paragraphs per chunk again, this needs
    chunk-level paragraph *range* handling (the paragraph just past this
    chunk's own range, not `paragraph_ids[0] +/- 1`) instead of a single-id
    lookup — not built now, since it isn't the shipped chunking scheme.

    For each direction, the resolved chunk is only returned if it exists
    *and* shares both `work_id` and `section_id` (Sprint 1) with the current
    chunk — the section-boundary rule: a neighbor is never offered across a
    section edge, even when the adjacent paragraph_id exists (in a
    different, adjacent section). `None` for a direction covers both that
    case and simply running out of paragraphs at the start/end of the work.

    Reuses `src.paragraph_chunk_map.resolve_chunk_ids` (Sprint 11) for the
    paragraph_id -> chunk_id lookup rather than reimplementing it — see that
    module's docstring."""
    client = get_qdrant_client()
    current = fetch_chunk_summary(client, chunk_id)
    if current is None:
        raise HTTPException(status_code=404, detail=f"chunk_id {chunk_id} not found")

    if len(current.paragraph_ids) != 1:
        # Should not happen against the current 1-paragraph-per-chunk
        # corpus (see docstring's known simplification) — no neighbors
        # offered rather than guessing which paragraph is "adjacent".
        return ChunkNeighborsResponse(previous=None, next=None)

    unit = parse_passage_id(current.paragraph_ids[0])

    def resolve(target_index: int) -> ChunkNeighborSummary | None:
        if target_index < 1:
            return None
        target = passage_id(unit.work_id, unit.section, target_index, unit.corpus_id)
        matches = resolve_chunk_ids(unit.work_id, target)
        if len(matches) != 1:
            return None
        candidate = fetch_chunk_summary(client, matches[0])
        if candidate is None:
            return None
        if candidate.work_id != current.work_id or candidate.section_id != current.section_id:
            return None
        return candidate

    return ChunkNeighborsResponse(previous=resolve(unit.number - 1), next=resolve(unit.number + 1))


@app.get("/turns/{turn_id}", response_model=TurnDetailResponse)
def get_turn(turn_id: int, session: Session = Depends(get_session)) -> TurnDetailResponse:
    """Full turn state assembled from persisted rows, so a reloaded page
    recovers a turn even if the live session that produced it is gone.
    Chunk *content* is the exception: it's re-fetched live from Qdrant by chunk_id
    (`fetch_chunk_input`) since `retrieved_chunks` never stores text
    (src/api/schemas.py's `RetrievedChunkOut` docstring). 404 if `turn_id`
    is unknown."""
    turn = persistence.get_turn_or_404(session, turn_id)
    retrieved_chunks = persistence.get_retrieved_chunks(session, turn_id)

    client = get_qdrant_client()
    retrieved_chunk_outs = []
    for row in retrieved_chunks:
        chunk_input = fetch_chunk_input(client, row.chunk_id, row.score)
        retrieved_chunk_outs.append(
            RetrievedChunkOut(
                chunk_id=row.chunk_id,
                rank=row.rank,
                score=row.score,
                text=chunk_input.text if chunk_input is not None else "",
                work_id=chunk_input.work_id if chunk_input is not None else "",
                section_path=chunk_input.section_path if chunk_input is not None else "",
                paragraph_ids=chunk_input.paragraph_ids if chunk_input is not None else [],
                page_start=chunk_input.page_start if chunk_input is not None else PageRef(),
                page_end=chunk_input.page_end if chunk_input is not None else PageRef(),
            )
        )

    # Chunk-neighbor-persistence fix (docs/legacy/ROADMAP.md): resolved the same
    # way retrieved_chunks are above — live from Qdrant by chunk_id, a
    # missing one simply dropped (accepted reindex-gap limitation, module
    # docstring) rather than fabricated.
    neighbor_chunk_ids = persistence.get_neighbor_chunk_ids(session, turn_id)
    neighbor_chunks = [
        summary
        for summary in (fetch_chunk_summary(client, chunk_id) for chunk_id in neighbor_chunk_ids)
        if summary is not None
    ]

    return TurnDetailResponse(
        turn_id=turn.id,
        conversation_id=turn.conversation_id,
        query=turn.query,
        created_at=turn.created_at,
        retrieved_chunks=retrieved_chunk_outs,
        work_ids=turn.work_ids,
        date_range=turn.date_range,
        included_chunk_ids=turn.included_chunk_ids,
        neighbor_chunks=neighbor_chunks,
    )


def _summary(session: Session, conversation: Conversation) -> ConversationSummaryOut:
    message = persistence.get_first_message(session, conversation.id)
    return ConversationSummaryOut(
        conversation_id=conversation.id,
        created_at=conversation.created_at,
        title=conversation.title,
        first_query=message or persistence.get_first_turn_query(session, conversation.id),
        kind="search" if message is None else "chat",
    )


@app.get("/conversations", response_model=ConversationListResponse)
def list_conversations(session: Session = Depends(get_session)) -> ConversationListResponse:
    """Sprint 8 (frontend) addition: newest-first conversation summaries for
    the sidebar and the landing page's "last conversation" lookup (module
    docstring's "Sprint 8 additions" note) — Sprint 7 only shipped
    lookup-by-id."""
    conversations = persistence.list_conversations(session)
    return ConversationListResponse(conversations=[_summary(session, c) for c in conversations])


@app.patch("/conversations/{conversation_id}", response_model=ConversationSummaryOut)
def rename_conversation(
    conversation_id: int, body: RenameConversationRequest, session: Session = Depends(get_session)
) -> ConversationSummaryOut:
    """Sprint 8 (frontend) addition: the sidebar's rename action. 404 if
    `conversation_id` is unknown."""
    conversation = persistence.rename_conversation(session, conversation_id, body.title)
    return _summary(session, conversation)


@app.delete("/conversations/{conversation_id}", status_code=204, dependencies=[Depends(end_run)])
def delete_conversation(conversation_id: int, session: Session = Depends(get_session)) -> None:
    """Sprint 8 (frontend) addition: the sidebar's delete action, cascading
    through every child row (module docstring). 404 if `conversation_id` is
    unknown. An inquiry in progress in it is stopped first; its trace stays."""
    persistence.delete_conversation(session, conversation_id)


@app.get("/conversations/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(
    conversation_id: int, session: Session = Depends(get_session)
) -> ConversationDetailResponse:
    """The turns in a conversation (id, query, created_at) — enough for a
    history sidebar (Sprint 8); use `GET /turns/{id}` for full per-turn
    detail. 404 if `conversation_id` is unknown."""
    persistence.get_conversation_or_404(session, conversation_id)
    turns = persistence.get_conversation_turns(session, conversation_id)
    return ConversationDetailResponse(
        conversation_id=conversation_id,
        turns=[
            ConversationTurnOut(turn_id=turn.id, query=turn.query, created_at=turn.created_at)
            for turn in turns
        ],
    )
