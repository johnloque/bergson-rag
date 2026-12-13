"""Unit tests for src/retrieval/confidence.py."""

from __future__ import annotations

import pytest
from qdrant_client import QdrantClient

from src.indexing.embeddings import DenseEmbedder, SparseEmbedder
from src.indexing.qdrant_index import COLLECTION_NAME
from src.retrieval.confidence import retrieval_confidence_tier
from src.retrieval.hybrid import RetrievedChunk, hybrid_search
from src.retrieval.reranking import CrossEncoderReranker, RerankedChunk, rerank

QDRANT_URL = "http://localhost:6333"

# Q009 (eval/questions.yaml): hybrid_search + rerank never surfaces the
# gold chunk (bergson_1907_EC_s5_c92) among its top candidates, a genuine retrieval miss.
Q009_QUERY = "Quelle thèse Bergson explique-t-il en décrivant la grande chevauchée du vivant ?"

_EMPTY = dict(
    work_id="",
    section_id="",
    section_path="",
    paragraph_ids=[],
    page_start={},
    page_end={},
    text="",
)


def _reranked(chunk_id: str, score: float) -> RerankedChunk:
    return RerankedChunk(rerank_score=score, rrf_score=score, chunk_id=chunk_id, **_EMPTY)


@pytest.mark.parametrize(
    ("best", "tier"),
    [(0.10, "très faible"), (0.30, "faible"), (0.50, "moyenne"), (0.70, "élevée")],
)
def test_tier_follows_the_best_rerank_score(best, tier):
    chunks = [_reranked("a", 0.05), _reranked("b", best)]
    assert retrieval_confidence_tier(chunks) == tier


def test_selection_without_rerank_scores_defaults_to_moyenne():
    assert retrieval_confidence_tier([RetrievedChunk(score=0.9, chunk_id="a", **_EMPTY)]) == (
        "moyenne"
    )


def _collection_populated() -> bool:
    try:
        client = QdrantClient(url=QDRANT_URL)
        if not client.collection_exists(COLLECTION_NAME):
            return False
        return client.count(collection_name=COLLECTION_NAME).count > 0
    except Exception:
        return False


@pytest.mark.slow
@pytest.mark.skipif(
    not _collection_populated(),
    reason="Qdrant not reachable or `bergson_chunks` empty — run `docker compose up qdrant` "
    "and scripts/build_index.py first",
)
def test_q009_persistent_retrieval_miss_gets_very_low_tier():
    client = QdrantClient(url=QDRANT_URL)
    candidates = hybrid_search(client, Q009_QUERY, DenseEmbedder(), SparseEmbedder(), limit=10)
    reranked = rerank(Q009_QUERY, candidates, CrossEncoderReranker())[:5]
    assert reranked
    assert retrieval_confidence_tier(reranked) == "très faible"
