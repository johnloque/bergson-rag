"""Conversions between the API's Pydantic schemas (src/api/schemas.py) and
the retrieval dataclasses (`src.retrieval.hybrid.RetrievedChunk`,
`src.retrieval.reranking.RerankedChunk`). Pure adaptation, no business logic.
"""

from __future__ import annotations

from qdrant_client import QdrantClient

from src.api.schemas import (
    ChunkInput,
    ChunkNeighborSummary,
    ChunkResult,
    ConfidencePreviewChunk,
    PageRef,
)
from src.indexing.qdrant_index import COLLECTION_NAME, point_id_for
from src.retrieval.confidence import SelectedChunk
from src.retrieval.hybrid import RetrievedChunk
from src.retrieval.reranking import RerankedChunk


def confidence_preview_chunk_to_selected_chunk(chunk: ConfidencePreviewChunk) -> SelectedChunk:
    """A `RerankedChunk` when the client sent a score, else a plain
    `RetrievedChunk` (the "insufficient data" case `retrieval_confidence_tier`,
    src/retrieval/confidence.py, defaults to "moyenne" for). Only `chunk_id`
    and the score matter to that computation, so every other field is empty."""
    if chunk.score is None:
        return RetrievedChunk(
            score=0.0,
            work_id="",
            chunk_id=chunk.chunk_id,
            section_id="",
            section_path="",
            paragraph_ids=[],
            page_start={},
            page_end={},
            text="",
        )
    return RerankedChunk(
        rerank_score=chunk.score,
        rrf_score=chunk.score,
        work_id="",
        chunk_id=chunk.chunk_id,
        section_id="",
        section_path="",
        paragraph_ids=[],
        page_start={},
        page_end={},
        text="",
    )


def fetch_chunk_input(
    client: QdrantClient, chunk_id: str, score: float | None
) -> ChunkInput | None:
    """Rebuilds a `ChunkInput` by reading `chunk_id`'s current payload back
    from Qdrant — used by `GET /turns/{id}` (`src/api/main.py`)
    to reconstruct full chunk content for a persisted turn, since
    `retrieved_chunks` (`src/api/models.py`) stores only `chunk_id`/`rank`/
    `score`, never chunk text. `score` comes from the caller's own
    persisted `retrieved_chunks` row, not from Qdrant.

    Returns `None` if `chunk_id` is no longer indexed (e.g. a reindex
    since this turn was recorded) — the known, documented limitation
    (`src/api/models.py`'s module docstring) rather than a hard failure:
    the caller drops it from the reconstructed chunk set instead of
    crashing on a stale reference.
    """
    points = client.retrieve(
        collection_name=COLLECTION_NAME, ids=[point_id_for(chunk_id)], with_payload=True
    )
    if not points:
        return None
    payload = points[0].payload or {}
    return ChunkInput(
        chunk_id=payload["chunk_id"],
        work_id=payload["work_id"],
        section_path=payload["section_path"],
        paragraph_ids=payload["paragraph_ids"],
        page_start=payload["page_start"],
        page_end=payload["page_end"],
        text=payload["text"],
        score=score,
    )


def fetch_chunk_summary(client: QdrantClient, chunk_id: str) -> ChunkNeighborSummary | None:
    """Like `fetch_chunk_input` above, but keeps `section_id` (which
    `ChunkInput` does not carry) and drops `score` instead, since neither the current chunk nor a
    resolved neighbor in GET /chunks/{chunk_id}/neighbors
    (`src/api/main.py`) has a retrieval score to carry. Used to resolve both
    the current chunk's and each neighbor candidate's work/section identity
    for that endpoint's same-section boundary check.

    Returns `None` if `chunk_id` is no longer indexed — same accepted
    reindex-gap limitation as `fetch_chunk_input`."""
    points = client.retrieve(
        collection_name=COLLECTION_NAME, ids=[point_id_for(chunk_id)], with_payload=True
    )
    if not points:
        return None
    payload = points[0].payload or {}
    return ChunkNeighborSummary(
        chunk_id=payload["chunk_id"],
        work_id=payload["work_id"],
        section_id=payload["section_id"],
        section_path=payload["section_path"],
        paragraph_ids=payload["paragraph_ids"],
        page_start=payload["page_start"],
        page_end=payload["page_end"],
        text=payload["text"],
    )


def selected_chunk_to_result(chunk: SelectedChunk) -> ChunkResult:
    """The `/retrieve` response's per-chunk score is the reranked
    cross-encoder score when `chunk` was reranked, else the raw RRF-fused
    score — whichever this chunk actually carries."""
    score = chunk.rerank_score if isinstance(chunk, RerankedChunk) else chunk.score
    return ChunkResult(
        chunk_id=chunk.chunk_id,
        work_id=chunk.work_id,
        section_path=chunk.section_path,
        paragraph_ids=chunk.paragraph_ids,
        page_start=PageRef(**chunk.page_start),
        page_end=PageRef(**chunk.page_end),
        text=chunk.text,
        score=score,
    )
