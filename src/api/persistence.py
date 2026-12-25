"""DB-facing helper functions for the Sprint 7b API (docs/legacy/ROADMAP.md,
Sprint 7). `src/api/main.py` orchestrates; this module is where the actual
SQLModel session operations live, keeping the endpoint functions thin —
same "thin wrapper around an already-tested function" discipline Sprint 7a
established for the compute endpoints, applied here to persistence instead.

Every "not found" case (unknown turn_id, conversation_id) raises
`fastapi.HTTPException(404, ...)` directly from here rather than via a
sentinel return value the caller has to check.
"""

from __future__ import annotations

from collections.abc import Sequence

from fastapi import HTTPException
from sqlmodel import Session, select

from src.api.models import (
    ChatMessageRow,
    Conversation,
    IncludedNeighborChunkRow,
    RetrievedChunkRow,
    Turn,
)
from src.api.schemas import ChunkInput, ChunkResult


def create_turn(
    session: Session,
    conversation_id: int | None,
    query: str,
    work_ids: list[str] | None = None,
    date_range: dict | None = None,
) -> Turn:
    """`/retrieve`'s turn-creation rule (docs/legacy/ROADMAP.md, Sprint 10
    turn-lifecycle fix): a query always starts a brand-new turn immediately —
    `conversation_id` absent also creates a new conversation; given, it must
    already exist (404 if unknown).

    `work_ids`/`date_range` (Sprint 12 filter UI) are persisted here, at
    turn creation, before `filtered_hybrid_search` even runs — so the
    applied filter is recoverable via `GET /turns/{id}` even for a turn
    whose retrieval never got a chance to finish (a request that errored,
    or a page reload racing it)."""
    if conversation_id is not None:
        conversation = session.get(Conversation, conversation_id)
        if conversation is None:
            raise HTTPException(
                status_code=404, detail=f"conversation_id {conversation_id} not found"
            )
    else:
        conversation = Conversation()
        session.add(conversation)
        session.commit()
        session.refresh(conversation)

    turn = Turn(
        conversation_id=conversation.id, query=query, work_ids=work_ids, date_range=date_range
    )
    session.add(turn)
    session.commit()
    session.refresh(turn)
    return turn


def save_retrieved_chunks(
    session: Session, turn_id: int, chunks: Sequence[ChunkInput] | Sequence[ChunkResult]
) -> None:
    """Replaces `turn_id`'s chunk set wholesale. `/retrieve` (src/api/main.py)
    is the only caller (docs/legacy/ROADMAP.md, Sprint 10 turn-lifecycle fix) — it
    runs exactly once per turn, right when the turn is created, so "replace
    wholesale" and "the turn's one true retrieved-chunk set" coincide."""
    existing = session.exec(
        select(RetrievedChunkRow).where(RetrievedChunkRow.turn_id == turn_id)
    ).all()
    for row in existing:
        session.delete(row)
    for rank, chunk in enumerate(chunks):
        score = chunk.score if chunk.score is not None else 0.0
        session.add(
            RetrievedChunkRow(turn_id=turn_id, chunk_id=chunk.chunk_id, rank=rank, score=score)
        )
    session.commit()


def set_included_chunk_ids(session: Session, turn_id: int, chunk_ids: list[str]) -> None:
    """Replaces `Turn.included_chunk_ids` wholesale — the client always
    sends its full current included set (`state/turnUi.tsx`'s `included`
    map, chunk rail-origin only), not a delta to apply. 404s if `turn_id`
    is unknown."""
    turn = session.get(Turn, turn_id)
    if turn is None:
        raise HTTPException(status_code=404, detail=f"turn_id {turn_id} not found")
    turn.included_chunk_ids = chunk_ids
    session.add(turn)
    session.commit()


def set_neighbor_chunk_ids(session: Session, turn_id: int, chunk_ids: list[str]) -> None:
    """Replaces the turn's manually-included neighbor chunk set wholesale —
    same "client sends its full current set" contract as
    `save_retrieved_chunks` and `set_included_chunk_ids` above, not an
    incremental upsert. 404s if `turn_id` is unknown."""
    if session.get(Turn, turn_id) is None:
        raise HTTPException(status_code=404, detail=f"turn_id {turn_id} not found")
    existing = session.exec(
        select(IncludedNeighborChunkRow).where(IncludedNeighborChunkRow.turn_id == turn_id)
    ).all()
    for row in existing:
        session.delete(row)
    for chunk_id in chunk_ids:
        session.add(IncludedNeighborChunkRow(turn_id=turn_id, chunk_id=chunk_id))
    session.commit()


def get_neighbor_chunk_ids(session: Session, turn_id: int) -> list[str]:
    rows = session.exec(
        select(IncludedNeighborChunkRow).where(IncludedNeighborChunkRow.turn_id == turn_id)
    ).all()
    return [row.chunk_id for row in rows]


def get_turn_or_404(session: Session, turn_id: int) -> Turn:
    turn = session.get(Turn, turn_id)
    if turn is None:
        raise HTTPException(status_code=404, detail=f"turn_id {turn_id} not found")
    return turn


def get_retrieved_chunks(session: Session, turn_id: int) -> list[RetrievedChunkRow]:
    return list(
        session.exec(
            select(RetrievedChunkRow)
            .where(RetrievedChunkRow.turn_id == turn_id)
            .order_by(RetrievedChunkRow.rank)
        ).all()
    )


def get_conversation_or_404(session: Session, conversation_id: int) -> Conversation:
    conversation = session.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail=f"conversation_id {conversation_id} not found")
    return conversation


def get_conversation_turns(session: Session, conversation_id: int) -> list[Turn]:
    return list(
        session.exec(
            select(Turn).where(Turn.conversation_id == conversation_id).order_by(Turn.id)
        ).all()
    )


# --- Sprint 8 (frontend) additions ------------------------------------------
#
# The sidebar (docs/legacy/ROADMAP.md, Sprint 8, Screen 2) needs to enumerate
# conversations, rename them, and delete them — none of which Sprint 7
# exposed (it only shipped lookup-by-id). Added here rather than deferred to
# a client-side workaround since there is no other way to reconstruct "the
# list of conversations" or "the last conversation" from persisted state.


def list_conversations(session: Session) -> list[Conversation]:
    """Newest first — what both the sidebar list and the landing page's
    "last conversation" lookup need."""
    return list(session.exec(select(Conversation).order_by(Conversation.id.desc())).all())


def get_first_turn_query(session: Session, conversation_id: int) -> str | None:
    """The earliest turn's query in a conversation — the raw material for
    the sidebar's auto-generated title (truncation is a display concern,
    left to the frontend)."""
    turn = session.exec(
        select(Turn).where(Turn.conversation_id == conversation_id).order_by(Turn.id).limit(1)
    ).first()
    return turn.query if turn is not None else None


def get_first_message(session: Session, conversation_id: int) -> str | None:
    """The question that opened a thread of the chat, or None when the conversation is a search."""
    first = session.get(ChatMessageRow, (conversation_id, 0))
    return first and "".join(part["text"] for part in first.parts if part["type"] == "text")


def get_chat_messages(session: Session, conversation_id: int) -> list[dict]:
    """The messages of a thread, as the browser shows them (src/api/chat.py)."""
    rows = session.exec(
        select(ChatMessageRow)
        .where(ChatMessageRow.conversation_id == conversation_id)
        .order_by(ChatMessageRow.rank)
    ).all()
    kept = ("id", "role", "status", "parts", "trace_id")
    return [
        {k: v for k in kept if (v := getattr(row, k)) is not None or row.role == "assistant"}
        for row in rows
    ]


def save_chat_messages(
    session: Session, conversation_id: int, messages: list[dict], first: int = 0
) -> None:
    """Writes messages from the rank `first` on, over what they were."""
    for rank, message in enumerate(messages, first):
        session.merge(ChatMessageRow(conversation_id=conversation_id, rank=rank, **message))
    session.commit()


def rename_conversation(session: Session, conversation_id: int, title: str) -> Conversation:
    conversation = get_conversation_or_404(session, conversation_id)
    conversation.title = title
    session.add(conversation)
    session.commit()
    session.refresh(conversation)
    return conversation


def delete_conversation(session: Session, conversation_id: int) -> None:
    """Cascades manually — SQLite foreign keys aren't enforced with
    `ON DELETE CASCADE` here (no migration system, `src/api/db.py`), so
    child rows keyed by turn_id are removed explicitly, deepest first."""
    conversation = get_conversation_or_404(session, conversation_id)
    turn_ids = [t.id for t in get_conversation_turns(session, conversation_id)]
    for turn_id in turn_ids:
        for row in get_retrieved_chunks(session, turn_id):
            session.delete(row)
        for row in session.exec(
            select(IncludedNeighborChunkRow).where(IncludedNeighborChunkRow.turn_id == turn_id)
        ).all():
            session.delete(row)
        session.delete(session.get(Turn, turn_id))
    for message in session.exec(
        select(ChatMessageRow).where(ChatMessageRow.conversation_id == conversation_id)
    ).all():
        session.delete(message)
    session.delete(conversation)
    session.commit()
