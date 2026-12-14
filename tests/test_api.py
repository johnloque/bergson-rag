"""Unit tests for src/api/main.py: retrieval, confidence preview, chunk
neighbors. Real gold-dataset queries/chunks (Q002, Q009), no synthetic text.
Skip marks are per test: the 422/404 tests need neither Qdrant nor a model.
Persistence coverage (GET /turns, GET /conversations, rail state, cascades)
lives in tests/test_persistence.py.

Each test gets its own isolated in-memory SQLite DB (the `engine`/`client`
fixtures below), so persisted rows never leak between tests or into the
real dev database (`data/app.db`, src/api/db.py).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine, select

from src.api.db import get_session
from src.api.main import app
from src.api.models import RetrievedChunkRow, Turn
from src.indexing.embeddings import DenseEmbedder, SparseEmbedder
from src.indexing.qdrant_index import COLLECTION_NAME
from src.paragraph_chunk_map import DEFAULT_CHUNKS_DIR
from src.retrieval.hybrid import hybrid_search
from src.retrieval.reranking import CrossEncoderReranker, rerank

QDRANT_URL = "http://localhost:6333"

# Q002 (eval/questions.yaml, ground_truth "any") — the "known-
# strong query" case: any one of its three gold chunk_ids suffices as
# evidence (docs/legacy/ROADMAP.md, evaluation methodology). Same chunk used as
# the "strong case" in tests/test_guardrail.py.
Q002_QUERY = (
    "Quelle thèse Bergson explique-t-il à travers l'image de la fonte d'un morceau de "
    "sucre dans un verre d'eau ?"
)
Q002_GOLD_CHUNK_IDS = frozenset(
    {"bergson_1907_EC_s3_c15", "bergson_1907_EC_s6_c82", "bergson_1934_PM_s2_c13"}
)
Q002_CHUNK_ID = "bergson_1907_EC_s3_c15"

# Q009 (eval/questions.yaml) — same confirmed, persistent retrieval miss
# as tests/test_confidence.py's own Q009 case: the real hybrid_search +
# rerank pipeline never surfaces the correct gold chunk among its top
# candidates for this query, tops out at a "très faible" tier.
Q009_QUERY = "Quelle thèse Bergson explique-t-il en décrivant la grande chevauchée du vivant ?"


def _collection_populated() -> bool:
    try:
        client = QdrantClient(url=QDRANT_URL)
        if not client.collection_exists(COLLECTION_NAME):
            return False
        return client.count(collection_name=COLLECTION_NAME).count > 0
    except Exception:
        return False


_qdrant_skip = pytest.mark.skipif(
    not _collection_populated(),
    reason="Qdrant not reachable or `bergson_chunks` empty — run `docker compose up qdrant` "
    "and scripts/build_index.py first",
)

# GET /chunks/{chunk_id}/neighbors (docs/legacy/ROADMAP.md, Sprint 12
# `feat/chunk-neighbor-expansion`) needs both the indexed Qdrant collection
# (for chunk payloads) and the local chunks build artifact (for the
# paragraph_id -> chunk_id lookup, src/paragraph_chunk_map.py) — same
# discipline as tests/test_paragraph_chunk_map.py's own skip.
_neighbor_skip = pytest.mark.skipif(
    not _collection_populated() or not DEFAULT_CHUNKS_DIR.exists(),
    reason="Qdrant not reachable/empty, or data/processed/chunks not built — run "
    "`docker compose up qdrant`, scripts/run_ingestion.py, and scripts/build_index.py first",
)


@pytest.fixture(scope="module")
def qdrant_client() -> QdrantClient:
    return QdrantClient(url=QDRANT_URL)


@pytest.fixture(scope="module")
def reranker() -> CrossEncoderReranker:
    return CrossEncoderReranker()


@pytest.fixture(scope="module")
def dense_embedder() -> DenseEmbedder:
    return DenseEmbedder()


@pytest.fixture(scope="module")
def sparse_embedder() -> SparseEmbedder:
    return SparseEmbedder()


@pytest.fixture()
def engine():
    """A fresh, isolated in-memory SQLite DB per test — `StaticPool` so the
    single shared in-memory connection survives across the multiple
    `Session`s a request cycle opens (plain in-memory SQLite gives each new
    connection its own empty DB, which would silently lose everything
    written by a prior request in the same test)."""
    test_engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(test_engine)
    return test_engine


@pytest.fixture()
def client(engine) -> TestClient:
    def _get_session_override():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = _get_session_override
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


# --- /retrieve --------------------------------------------------------------


@pytest.mark.slow
@_qdrant_skip
def test_retrieve_known_strong_query_returns_expected_chunk(client):
    response = client.post("/retrieve", json={"query": Q002_QUERY, "top_k": 5})
    assert response.status_code == 200
    body = response.json()
    chunk_ids = {c["chunk_id"] for c in body["chunks"]}
    assert chunk_ids & Q002_GOLD_CHUNK_IDS


@pytest.mark.slow
@_qdrant_skip
def test_retrieve_persists_turn_and_retrieved_chunks(client, engine):
    """docs/legacy/ROADMAP.md, Sprint 10 turn-lifecycle fix: /retrieve creates the
    turn (and a new conversation) immediately, and the chunk set it returns
    is already persisted."""
    response = client.post("/retrieve", json={"query": Q002_QUERY, "top_k": 5})
    assert response.status_code == 200
    body = response.json()
    turn_id = body["turn_id"]
    conversation_id = body["conversation_id"]
    assert turn_id
    assert conversation_id

    with Session(engine) as session:
        turn = session.get(Turn, turn_id)
        assert turn is not None
        assert turn.query == Q002_QUERY
        assert turn.conversation_id == conversation_id
        rows = session.exec(
            select(RetrievedChunkRow).where(RetrievedChunkRow.turn_id == turn_id)
        ).all()
        assert {r.chunk_id for r in rows} == {c["chunk_id"] for c in body["chunks"]}


@pytest.mark.slow
@_qdrant_skip
def test_retrieve_second_call_with_conversation_id_reuses_conversation(client, engine):
    first = client.post("/retrieve", json={"query": Q002_QUERY, "top_k": 3})
    conversation_id = first.json()["conversation_id"]

    second = client.post(
        "/retrieve", json={"query": Q009_QUERY, "top_k": 3, "conversation_id": conversation_id}
    )
    assert second.status_code == 200
    body = second.json()
    assert body["conversation_id"] == conversation_id
    assert body["turn_id"] != first.json()["turn_id"]


def test_retrieve_unknown_conversation_id_returns_404(client):
    response = client.post("/retrieve", json={"query": Q002_QUERY, "conversation_id": 999999})
    assert response.status_code == 404


def test_retrieve_malformed_body_returns_422(client):
    assert client.post("/retrieve", json={"top_k": 5}).status_code == 422
    assert client.post("/retrieve", json={"query": 123}).status_code == 422


def test_retrieve_malformed_date_range_returns_422(client):
    """docs/legacy/ROADMAP.md, Sprint 11: `date_range.start > end` and an unknown
    `mode` are both rejected at the request-validation layer — full filtering
    semantics coverage lives in tests/test_filtering.py, this is just the
    endpoint-level plumbing check."""
    response = client.post(
        "/retrieve", json={"query": Q002_QUERY, "date_range": {"start": 2000, "end": 1000}}
    )
    assert response.status_code == 422
    response = client.post(
        "/retrieve",
        json={"query": Q002_QUERY, "date_range": {"start": 1900, "end": 2000, "mode": "bogus"}},
    )
    assert response.status_code == 422


@pytest.mark.slow
@_qdrant_skip
def test_retrieve_applies_work_ids_and_date_range_filters(client):
    """docs/legacy/ROADMAP.md, Sprint 11: `/retrieve` threads `work_ids`/
    `date_range` through to `filtered_hybrid_search` — the endpoint-level
    plumbing check for the filtering logic tests/test_filtering.py covers in
    depth. 1907_EC (1907) is Q002's other gold work; the range [1900, 1910]
    includes it but excludes 1934_PM (1934), Q002's third gold work."""
    response = client.post(
        "/retrieve",
        json={
            "query": Q002_QUERY,
            "top_k": 5,
            "work_ids": ["1907_EC"],
            "date_range": {"start": 1900, "end": 1910, "mode": "publication"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["chunks"]
    assert {c["work_id"] for c in body["chunks"]} == {"1907_EC"}


@pytest.mark.slow
@_qdrant_skip
def test_retrieve_echoes_and_persists_applied_filter(client):
    """docs/legacy/ROADMAP.md, Sprint 12 filter UI: `RetrieveResponse` and a later
    `GET /turns/{id}` both echo back exactly the work_ids/date_range that
    was applied to a turn — None for a call that set neither, matching
    `RetrieveRequest`'s own omitted-parameter contract exactly rather than
    an explicit "all works"/"full span" default, and the given values
    otherwise. This is what lets a reloaded page reconstruct which filter
    (if any) produced a turn's results, since retrieval itself has no
    other record of it (src/api/models.py's `Turn.work_ids`/`date_range`)."""
    unfiltered = client.post("/retrieve", json={"query": Q002_QUERY, "top_k": 3})
    assert unfiltered.status_code == 200
    unfiltered_body = unfiltered.json()
    assert unfiltered_body["work_ids"] is None
    assert unfiltered_body["date_range"] is None

    filtered = client.post(
        "/retrieve",
        json={
            "query": Q002_QUERY,
            "top_k": 3,
            "work_ids": ["1907_EC"],
            "date_range": {"start": 1900, "end": 1910, "mode": "publication"},
        },
    )
    assert filtered.status_code == 200
    filtered_body = filtered.json()
    assert filtered_body["work_ids"] == ["1907_EC"]
    assert filtered_body["date_range"] == {"start": 1900, "end": 1910, "mode": "publication"}

    # Persisted at turn creation (before retrieval itself runs) -- readable
    # back via GET /turns/{id}, independent of the live /retrieve response.
    turn_response = client.get(f"/turns/{filtered_body['turn_id']}")
    assert turn_response.status_code == 200
    turn_body = turn_response.json()
    assert turn_body["work_ids"] == ["1907_EC"]
    assert turn_body["date_range"] == {"start": 1900, "end": 1910, "mode": "publication"}

    unfiltered_turn = client.get(f"/turns/{unfiltered_body['turn_id']}")
    assert unfiltered_turn.status_code == 200
    assert unfiltered_turn.json()["work_ids"] is None
    assert unfiltered_turn.json()["date_range"] is None


@pytest.mark.slow
@_qdrant_skip
def test_confidence_preview_matches_q009_persistent_retrieval_miss(
    client, qdrant_client, dense_embedder, sparse_embedder, reranker
):
    """Q009 (eval/questions.yaml) — the same real hybrid_search + rerank
    pipeline, and the same confirmed persistent retrieval miss, as
    tests/test_confidence.py's own Q009 case: /confidence-preview must
    return "très faible" from the same (chunk_id, score) pairs."""
    candidates = hybrid_search(qdrant_client, Q009_QUERY, dense_embedder, sparse_embedder, limit=10)
    reranked = rerank(Q009_QUERY, candidates, reranker)[:5]
    assert reranked, "expected at least one retrieved chunk"

    response = client.post(
        "/confidence-preview",
        json={"chunks": [{"chunk_id": c.chunk_id, "score": c.rerank_score} for c in reranked]},
    )
    assert response.status_code == 200
    assert response.json()["retrieval_confidence_tier"] == "très faible"


def test_confidence_preview_malformed_body_returns_422(client):
    assert client.post("/confidence-preview", json={}).status_code == 422
    assert client.post("/confidence-preview", json={"chunks": []}).status_code == 422
    assert client.post("/confidence-preview", json={"chunks": [{"score": 0.5}]}).status_code == 422


# --- GET /chunks/{chunk_id}/neighbors ----------------------------------------
#
# Fixtures below are real chunk_ids from 1934_PM's current chunking
# (data/processed/chunks/1934_PM.json), hand-verified against that file:
# section bergson_1934_PM_s2 runs paragraphs 4-24 (chunks c4-c24), section
# bergson_1934_PM_s3 starts right after at paragraph 25 (chunk c25) — a real,
# adjacent-paragraph, different-section pair, not a synthetic one.

# Mid-section: both paragraph_id-1 and +1 exist and stay inside bergson_1934_PM_s2.
NEIGHBOR_MID_CHUNK_ID = "bergson_1934_PM_s2_c2"
NEIGHBOR_MID_PREV_ID = "bergson_1934_PM_s2_c1"
NEIGHBOR_MID_NEXT_ID = "bergson_1934_PM_s2_c3"

# Last chunk of bergson_1934_PM_s2: paragraph_id+1 (p25) exists but resolves to
# bergson_1934_PM_s3_c1, which belongs to the next section (bergson_1934_PM_s3) — the actual
# section-boundary regression case, not just "no more paragraphs".
NEIGHBOR_SECTION_LAST_CHUNK_ID = "bergson_1934_PM_s2_c21"
NEIGHBOR_SECTION_LAST_PREV_ID = "bergson_1934_PM_s2_c20"

# First chunk of bergson_1934_PM_s3: paragraph_id-1 (p24) exists but resolves to
# bergson_1934_PM_s2_c21, which belongs to the previous section (bergson_1934_PM_s2).
NEIGHBOR_SECTION_FIRST_CHUNK_ID = "bergson_1934_PM_s3_c1"
NEIGHBOR_SECTION_FIRST_NEXT_ID = "bergson_1934_PM_s3_c2"


@pytest.mark.slow
@_neighbor_skip
def test_chunk_neighbors_mid_section_returns_both_directions(client):
    response = client.get(f"/chunks/{NEIGHBOR_MID_CHUNK_ID}/neighbors")
    assert response.status_code == 200
    body = response.json()
    assert body["previous"]["chunk_id"] == NEIGHBOR_MID_PREV_ID
    assert body["next"]["chunk_id"] == NEIGHBOR_MID_NEXT_ID


@pytest.mark.slow
@_neighbor_skip
def test_chunk_neighbors_at_section_end_has_no_next(client):
    """Last paragraph of a section: `next` resolves to a real chunk_id, but
    it's in the following section — must come back null, not that chunk."""
    response = client.get(f"/chunks/{NEIGHBOR_SECTION_LAST_CHUNK_ID}/neighbors")
    assert response.status_code == 200
    body = response.json()
    assert body["previous"]["chunk_id"] == NEIGHBOR_SECTION_LAST_PREV_ID
    assert body["next"] is None


@pytest.mark.slow
@_neighbor_skip
def test_chunk_neighbors_at_section_start_has_no_previous(client):
    """First paragraph of a section: `previous` resolves to a real chunk_id
    in the preceding section — must come back null (the section-boundary
    regression test: an existing paragraph_id-1 is not enough on its own)."""
    response = client.get(f"/chunks/{NEIGHBOR_SECTION_FIRST_CHUNK_ID}/neighbors")
    assert response.status_code == 200
    body = response.json()
    assert body["previous"] is None
    assert body["next"]["chunk_id"] == NEIGHBOR_SECTION_FIRST_NEXT_ID


@pytest.mark.slow
@_qdrant_skip
def test_chunk_neighbors_unknown_chunk_id_returns_404(client):
    response = client.get("/chunks/NOT_A_REAL_CHUNK_ID/neighbors")
    assert response.status_code == 404
