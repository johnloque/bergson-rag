"""Hybrid retrieval over the Sprint 2 Qdrant collection: dense (BGE-M3)
+ sparse (BM25-on-stems) prefetch, fused with Qdrant's native
Reciprocal Rank Fusion.

The query is used as-is, raw — no reformulation, no rewriting, no
decomposition. This is a deliberate Sprint 3 scope decision, not a
placeholder: query reformulation was dropped from this project's scope
entirely and remains a documented `exp/` candidate only, deferred
pending a larger gold dataset (docs/legacy/ROADMAP.md). Two related ideas are
likewise considered and intentionally not built this sprint, for the
same reason:
- BM25-on-stems vs. BM25-on-lemmas comparison (src/indexing/normalize.py
  already isolates this behind `Normalization.bm25_text` for later).
- Keyword-extraction / discourse-framing-noise filtering for dense
  queries — a possible future `exp/` once query_style-stratified recall
  data exists (eval/scripts/metrics.py breakdown), not hand-built now.

Fusion note: Qdrant's plain `FusionQuery(fusion=Fusion.RRF)` shortcut
silently uses an internal default constant (k=2) meant for local/testing
parity, not the literature value. The parameterized `RrfQuery(rrf=Rrf(k=...))`
form is what actually lets the server compute `1 / (k + rank)` with the
requested k — verified empirically against a live collection before
picking this form.
"""

from __future__ import annotations

from dataclasses import dataclass

from qdrant_client import QdrantClient, models

from src.indexing.embeddings import DenseEmbedder, SparseEmbedder
from src.indexing.normalize import query_bm25_text
from src.indexing.qdrant_index import (
    COLLECTION_NAME,
    DENSE_VECTOR_NAME,
    PAYLOAD_FIELDS,
    SPARSE_VECTOR_NAME,
)

RRF_K = 1  # cf eval/results/eval_hyperparam_sweep_n10_20260816T084507Z.md
DEFAULT_PREFETCH_LIMIT = 50


@dataclass(frozen=True)
class RetrievedChunk:
    score: float
    work_id: str
    chunk_id: str
    section_id: str
    section_path: str
    paragraph_ids: list[str]
    page_start: dict
    page_end: dict
    text: str


def _point_to_chunk(point: models.ScoredPoint) -> RetrievedChunk:
    payload = point.payload or {}
    return RetrievedChunk(score=point.score, **{field: payload[field] for field in PAYLOAD_FIELDS})


def dense_search(
    client: QdrantClient,
    query: str,
    dense_embedder: DenseEmbedder,
    limit: int = 10,
    collection_name: str = COLLECTION_NAME,
) -> list[RetrievedChunk]:
    """Dense-only (BGE-M3) search, no fusion — isolates the dense channel
    for hyperparameter comparisons (eval/scripts/run_hyperparam_sweep.py)."""
    dense_vector = dense_embedder.embed([query])[0]
    response = client.query_points(
        collection_name=collection_name,
        query=dense_vector,
        using=DENSE_VECTOR_NAME,
        limit=limit,
        with_payload=True,
    )
    return [_point_to_chunk(point) for point in response.points]


def sparse_search(
    client: QdrantClient,
    query: str,
    sparse_embedder: SparseEmbedder,
    limit: int = 10,
    collection_name: str = COLLECTION_NAME,
) -> list[RetrievedChunk]:
    """Sparse-only (BM25) search, no fusion — isolates the sparse channel
    for hyperparameter comparisons (eval/scripts/run_hyperparam_sweep.py)."""
    bm25_text = query_bm25_text(query)
    sparse_indices, sparse_values = sparse_embedder.embed_query([bm25_text])[0]
    response = client.query_points(
        collection_name=collection_name,
        query=models.SparseVector(indices=sparse_indices, values=sparse_values),
        using=SPARSE_VECTOR_NAME,
        limit=limit,
        with_payload=True,
    )
    return [_point_to_chunk(point) for point in response.points]


def hybrid_search(
    client: QdrantClient,
    query: str,
    dense_embedder: DenseEmbedder,
    sparse_embedder: SparseEmbedder,
    limit: int = 10,
    prefetch_limit: int = DEFAULT_PREFETCH_LIMIT,
    collection_name: str = COLLECTION_NAME,
    rrf_k: int = RRF_K,
    query_filter: models.Filter | None = None,
) -> list[RetrievedChunk]:
    """Dense + sparse prefetch on `query`, fused via Qdrant-native RRF
    (k=`rrf_k`, 1 by default: chosen on an exploratory sweep over 10 questions,
    not the 60 of Cormack et al. 2009).
    Deterministic given a fixed query and an unchanged index — both
    embedders and the fusion itself are non-random.

    `query_filter` (docs/legacy/ROADMAP.md, Sprint 11 retrieval filtering), when
    given, is applied to *both* channels' prefetch — a native, already-
    indexed Qdrant payload filter (e.g. on `work_id`) narrows the candidate
    set before dense/sparse search runs, rather than after fusion, so it's
    exact and doesn't cost recall the way a post-hoc filter over an
    already-truncated result would (src/retrieval/filtering.py, which is
    also where the one filter dimension that *can't* be expressed this way —
    per-individual-text dates — is handled instead, as a genuine
    post-retrieval filter over an over-fetched candidate set)."""
    dense_vector = dense_embedder.embed([query])[0]
    bm25_text = query_bm25_text(query)
    sparse_indices, sparse_values = sparse_embedder.embed_query([bm25_text])[0]

    # Qdrant's RRF merge has no deterministic tie-break for exactly-equal
    # scores: confirmed empirically (repeated identical queries against an
    # unchanged, single-segment collection) that when a tied pair straddles
    # the requested `limit`, which one gets truncated away flips from call
    # to call — not just their relative order. Sorting the already-truncated
    # response client-side can't fix that, since the dropped point is never
    # returned at all. So we ask Qdrant for the full fused candidate set
    # (bounded by prefetch_limit, same as each channel's own prefetch) and
    # do the truncation ourselves, after imposing a deterministic secondary
    # sort key (chunk_id) on top of Qdrant-native RRF scores.
    response = client.query_points(
        collection_name=collection_name,
        prefetch=[
            models.Prefetch(
                query=dense_vector,
                using=DENSE_VECTOR_NAME,
                limit=prefetch_limit,
                filter=query_filter,
            ),
            models.Prefetch(
                query=models.SparseVector(indices=sparse_indices, values=sparse_values),
                using=SPARSE_VECTOR_NAME,
                limit=prefetch_limit,
                filter=query_filter,
            ),
        ],
        query=models.RrfQuery(rrf=models.Rrf(k=rrf_k)),
        limit=prefetch_limit,
        with_payload=True,
    )
    chunks = sorted(
        (_point_to_chunk(point) for point in response.points),
        key=lambda chunk: (-chunk.score, chunk.chunk_id),
    )
    return chunks[:limit]
