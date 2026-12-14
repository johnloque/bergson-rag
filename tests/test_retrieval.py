"""Unit tests for src/retrieval/hybrid.py, run against a live Qdrant
instance with the collection already built (scripts/build_index.py) —
no synthetic fixtures, same discipline as tests/test_indexing.py.
Retrieval is read-only here; this suite does not (re)index the corpus.

Requires: Qdrant reachable at localhost:6333 with the `bergson_chunks`
collection populated.
"""

from __future__ import annotations

import pytest
from qdrant_client import QdrantClient, models

from src.indexing.embeddings import DenseEmbedder, SparseEmbedder
from src.indexing.qdrant_index import COLLECTION_NAME, DENSE_VECTOR_NAME, SPARSE_VECTOR_NAME
from src.retrieval.hybrid import hybrid_search

QDRANT_URL = "http://localhost:6333"

# "juxtaposer dans l'espace" is a literal phrase in bergson_1888_EDIC_s1_c1 (also
# used in tests/test_indexing.py): dense-only ranks it #1, sparse-only
# ranks it #4 on this corpus — a real overlap case for the fusion
# sanity check below, not a synthetic one.
QUERY = "juxtaposer dans l'espace"
KNOWN_CHUNK_ID = "bergson_1888_EDIC_s1_c1"


def _collection_populated() -> bool:
    try:
        client = QdrantClient(url=QDRANT_URL)
        if not client.collection_exists(COLLECTION_NAME):
            return False
        return client.count(collection_name=COLLECTION_NAME).count > 0
    except Exception:
        return False


pytestmark = [
    pytest.mark.skipif(
        not _collection_populated(),
        reason="Qdrant not reachable or `bergson_chunks` empty — run `docker compose up qdrant` "
        "and scripts/build_index.py first",
    ),
    pytest.mark.slow,
]


@pytest.fixture(scope="module")
def client():
    return QdrantClient(url=QDRANT_URL)


@pytest.fixture(scope="module")
def dense_embedder():
    return DenseEmbedder()


@pytest.fixture(scope="module")
def sparse_embedder():
    return SparseEmbedder()


def _single_channel_rank(client, using: str, query, chunk_id: str, limit: int = 50) -> int | None:
    hits = client.query_points(
        collection_name=COLLECTION_NAME, using=using, query=query, limit=limit, with_payload=True
    ).points
    for rank, hit in enumerate(hits, start=1):
        if hit.payload["chunk_id"] == chunk_id:
            return rank
    return None


def test_fusion_ranks_shared_chunk_at_least_as_high(client, dense_embedder, sparse_embedder):
    """A chunk present in both the dense and sparse top-k must not rank
    worse after RRF fusion than its best single-channel rank — the
    fusion mechanism itself, not retrieval quality, is under test."""
    from src.indexing.normalize import normalize_text

    dense_vector = dense_embedder.embed([QUERY])[0]
    bm25_text = normalize_text(QUERY).bm25_text
    sparse_indices, sparse_values = sparse_embedder.embed_query([bm25_text])[0]

    dense_rank = _single_channel_rank(client, DENSE_VECTOR_NAME, dense_vector, KNOWN_CHUNK_ID)
    sparse_rank = _single_channel_rank(
        client,
        SPARSE_VECTOR_NAME,
        models.SparseVector(indices=sparse_indices, values=sparse_values),
        KNOWN_CHUNK_ID,
    )
    assert (
        dense_rank is not None and sparse_rank is not None
    ), "fixture query/chunk must appear in both channels for this sanity check to be meaningful"

    fused = hybrid_search(client, QUERY, dense_embedder, sparse_embedder, limit=50)
    fused_rank = next(
        (rank for rank, chunk in enumerate(fused, start=1) if chunk.chunk_id == KNOWN_CHUNK_ID),
        None,
    )
    assert fused_rank is not None
    assert fused_rank <= min(dense_rank, sparse_rank)


def test_hybrid_search_is_deterministic(client, dense_embedder, sparse_embedder):
    """Same query against an unchanged index must return the same
    ranked chunk_ids and scores — no randomness anywhere in this path."""
    first = hybrid_search(client, QUERY, dense_embedder, sparse_embedder, limit=10)
    second = hybrid_search(client, QUERY, dense_embedder, sparse_embedder, limit=10)
    assert [c.chunk_id for c in first] == [c.chunk_id for c in second]
    assert [c.score for c in first] == [c.score for c in second]


# Q027 in eval/questions.yaml: bergson_1907_EC_s6_c112 and bergson_1932_2S_s4_c3 tie exactly at
# RRF score 0.2 for rank 10 (RRF_K = 1). Asked for limit=10 directly, Qdrant
# returns one or the other at random (26 and 34 times out of 60 identical
# calls), so this query fails without hybrid_search's client-side tie-break.
# The tie depends on RRF_K and on the corpus: re-derive it if either changes.
TIE_QUERY = "Le progrès moral suit-il une direction tracée d'avance ?"
TIE_CHUNK_IDS = frozenset({"bergson_1907_EC_s6_c112", "bergson_1932_2S_s4_c3"})


def test_hybrid_search_tie_break_is_deterministic(client, dense_embedder, sparse_embedder):
    """Repeated calls on a query with a confirmed exact-score tie at the
    limit boundary must return identical results every time, and the tied
    pair's relative order must match the (score desc, chunk_id asc)
    tie-break rule hybrid_search applies client-side."""
    runs = [
        hybrid_search(client, TIE_QUERY, dense_embedder, sparse_embedder, limit=10)
        for _ in range(20)
    ]
    first_ids = [c.chunk_id for c in runs[0]]
    first_scores = [c.score for c in runs[0]]
    for run in runs[1:]:
        assert [c.chunk_id for c in run] == first_ids
        assert [c.score for c in run] == first_scores

    # Sanity check that this really is the confirmed tie case, not a stale
    # fixture: both chunks must be tied for the score at the cutoff, and
    # exactly one — the one that sorts first by chunk_id — makes top 10.
    tied_present = [c for c in runs[0] if c.chunk_id in TIE_CHUNK_IDS]
    assert len(tied_present) == 1, (
        "expected exactly one of the tied pair within limit=10; if this fails, "
        "the tie may no longer exist on this corpus/collection and this test "
        "should be re-derived against a current tie case"
    )
    assert tied_present[0].chunk_id == min(TIE_CHUNK_IDS)
