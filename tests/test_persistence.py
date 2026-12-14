"""Persistence tests for src/api/: GET /turns/{id} and GET
/conversations/{id} assembled from persisted rows, the chunk-rail state
endpoints, the conversation delete cascade, and 404s on id-keyed lookups.
Endpoint plumbing/422 coverage lives in tests/test_api.py. Real corpus
chunk_ids (Q001, Q007 in eval/questions.yaml); each test gets its own
isolated in-memory SQLite DB (the `engine`/`client` fixtures below).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine, select

from src.api.db import get_session
from src.api.main import app
from src.api.models import (
    Conversation,
    IncludedNeighborChunkRow,
    RetrievedChunkRow,
    Turn,
)
from src.indexing.qdrant_index import COLLECTION_NAME, point_id_for

QDRANT_URL = "http://localhost:6333"

# Q001 (eval/questions.yaml) — real gold chunk.
Q001_QUERY = (
    "Quel usage Bergson fait-il de l'image de la boule de neige pour "
    "illustrer la perception du changement ?"
)
Q001_CHUNK_ID = "bergson_1907_EC_s3_c3"
# Q007 (eval/questions.yaml) — a second real chunk.
Q007_QUERY = (
    "Selon Bergson, en quoi la structure du langage est-elle source de problèmes en philosophie ?"
)
Q007_CHUNK_ID = "bergson_1888_EDIC_s1_c1"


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


@pytest.fixture(scope="module")
def qdrant_client() -> QdrantClient:
    return QdrantClient(url=QDRANT_URL)


@pytest.fixture()
def engine():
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


def _load_chunk_input(client: QdrantClient, chunk_id: str, score: float = 1.0) -> dict:
    point = client.retrieve(
        collection_name=COLLECTION_NAME, ids=[point_id_for(chunk_id)], with_payload=True
    )[0]
    payload = point.payload or {}
    return {
        "chunk_id": payload["chunk_id"],
        "work_id": payload["work_id"],
        "section_path": payload["section_path"],
        "paragraph_ids": payload["paragraph_ids"],
        "page_start": payload["page_start"],
        "page_end": payload["page_end"],
        "text": payload["text"],
        "score": score,
    }


def _create_turn(
    engine,
    query: str,
    conversation_id: int | None = None,
    retrieved_chunks: list[tuple[str, float]] | None = None,
) -> int:
    """Direct DB insertion of a turn, standing in for a prior /retrieve call.
    `retrieved_chunks` optionally seeds
    `retrieved_chunks` rows, mirroring what /retrieve now persists."""
    with Session(engine) as session:
        if conversation_id is not None:
            conversation = session.get(Conversation, conversation_id)
        else:
            conversation = Conversation()
            session.add(conversation)
            session.commit()
            session.refresh(conversation)
        turn = Turn(conversation_id=conversation.id, query=query)
        session.add(turn)
        session.commit()
        session.refresh(turn)
        for rank, (chunk_id, score) in enumerate(retrieved_chunks or []):
            session.add(
                RetrievedChunkRow(turn_id=turn.id, chunk_id=chunk_id, rank=rank, score=score)
            )
        session.commit()
        return turn.id


def test_get_turn_unknown_id_returns_404(client):
    assert client.get("/turns/999999").status_code == 404


# --- POST /turns/{id}/included-chunks, POST /turns/{id}/neighbor-chunks ----
# docs/legacy/ROADMAP.md, chunk-neighbor-persistence fix: the chunk rail's
# include/exclude state and manually-included neighbor chunks were
# previously client-only (frontend/src/state/turnUi.tsx) and lost on
# reload — these two endpoints persist them, and GET /turns/{id} reads
# them back.


@pytest.mark.slow
@_qdrant_skip
def test_get_turn_included_chunk_ids_defaults_to_null_until_set(client, engine):
    turn_id = _create_turn(engine, Q001_QUERY, retrieved_chunks=[(Q001_CHUNK_ID, 0.9)])
    body = client.get(f"/turns/{turn_id}").json()
    assert body["included_chunk_ids"] is None
    assert body["neighbor_chunks"] == []


@pytest.mark.slow
@_qdrant_skip
def test_set_included_chunks_persists_and_is_read_back_by_get_turn(client, engine):
    turn_id = _create_turn(
        engine,
        Q001_QUERY,
        retrieved_chunks=[(Q001_CHUNK_ID, 0.9), (Q007_CHUNK_ID, 0.5)],
    )
    response = client.post(f"/turns/{turn_id}/included-chunks", json={"chunk_ids": [Q001_CHUNK_ID]})
    assert response.status_code == 200
    assert response.json() == {"chunk_ids": [Q001_CHUNK_ID]}

    body = client.get(f"/turns/{turn_id}").json()
    assert body["included_chunk_ids"] == [Q001_CHUNK_ID]


@pytest.mark.slow
@_qdrant_skip
def test_set_included_chunks_replaces_wholesale(client, engine):
    turn_id = _create_turn(engine, Q001_QUERY, retrieved_chunks=[(Q001_CHUNK_ID, 0.9)])
    client.post(f"/turns/{turn_id}/included-chunks", json={"chunk_ids": [Q001_CHUNK_ID]})
    client.post(f"/turns/{turn_id}/included-chunks", json={"chunk_ids": []})

    body = client.get(f"/turns/{turn_id}").json()
    assert body["included_chunk_ids"] == []


def test_set_included_chunks_unknown_turn_id_returns_404(client):
    response = client.post("/turns/999999/included-chunks", json={"chunk_ids": []})
    assert response.status_code == 404


@pytest.mark.slow
@_qdrant_skip
def test_set_neighbor_chunks_persists_and_is_resolved_by_get_turn(client, engine, qdrant_client):
    """The neighbor chunk was never part of `retrieved_chunks` — only its
    chunk_id is sent and stored (`IncludedNeighborChunkRow`); full content
    is resolved live from Qdrant by GET /turns/{id}, same as
    `retrieved_chunks` already are."""
    turn_id = _create_turn(engine, Q001_QUERY, retrieved_chunks=[(Q001_CHUNK_ID, 0.9)])
    response = client.post(f"/turns/{turn_id}/neighbor-chunks", json={"chunk_ids": [Q007_CHUNK_ID]})
    assert response.status_code == 200
    assert response.json() == {"chunk_ids": [Q007_CHUNK_ID]}

    body = client.get(f"/turns/{turn_id}").json()
    assert len(body["neighbor_chunks"]) == 1
    neighbor = body["neighbor_chunks"][0]
    assert neighbor["chunk_id"] == Q007_CHUNK_ID
    expected = _load_chunk_input(qdrant_client, Q007_CHUNK_ID)
    assert neighbor["work_id"] == expected["work_id"]
    assert neighbor["paragraph_ids"] == expected["paragraph_ids"]
    assert neighbor["text"] == expected["text"]


@pytest.mark.slow
@_qdrant_skip
def test_set_neighbor_chunks_replaces_wholesale(client, engine):
    turn_id = _create_turn(engine, Q001_QUERY, retrieved_chunks=[(Q001_CHUNK_ID, 0.9)])
    client.post(f"/turns/{turn_id}/neighbor-chunks", json={"chunk_ids": [Q007_CHUNK_ID]})
    client.post(f"/turns/{turn_id}/neighbor-chunks", json={"chunk_ids": []})

    body = client.get(f"/turns/{turn_id}").json()
    assert body["neighbor_chunks"] == []


def test_set_neighbor_chunks_unknown_turn_id_returns_404(client):
    response = client.post("/turns/999999/neighbor-chunks", json={"chunk_ids": []})
    assert response.status_code == 404


# --- GET /conversations/{id} -------------------------------------------------


def test_get_conversation_lists_its_turns(client, engine):
    """Two turns in one conversation — direct DB insertion via
    `_create_turn`, standing in for two successive /retrieve calls,
    independent of Qdrant since GET /conversations/{id} only reads
    persisted turn rows."""
    turn_id_1 = _create_turn(engine, Q001_QUERY)
    with Session(engine) as session:
        conversation_id = session.get(Turn, turn_id_1).conversation_id
    _create_turn(engine, Q007_QUERY, conversation_id=conversation_id)

    response = client.get(f"/conversations/{conversation_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["conversation_id"] == conversation_id
    queries = [t["query"] for t in body["turns"]]
    assert queries == [Q001_QUERY, Q007_QUERY]


def test_get_conversation_unknown_id_returns_404(client):
    assert client.get("/conversations/999999").status_code == 404


def test_delete_conversation_removes_every_child_row(client, engine):
    turn_id = _create_turn(engine, Q001_QUERY, retrieved_chunks=[(Q001_CHUNK_ID, 0.9)])
    with Session(engine) as session:
        conversation_id = session.get(Turn, turn_id).conversation_id
        session.add(IncludedNeighborChunkRow(turn_id=turn_id, chunk_id=Q007_CHUNK_ID))
        session.commit()

    assert client.delete(f"/conversations/{conversation_id}").status_code == 204

    with Session(engine) as session:
        assert session.get(Conversation, conversation_id) is None
        assert session.get(Turn, turn_id) is None
        for table in (RetrievedChunkRow, IncludedNeighborChunkRow):
            assert session.exec(select(table).where(table.turn_id == turn_id)).all() == []
