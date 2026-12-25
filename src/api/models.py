"""SQLModel table definitions for the Sprint 7b persistence layer
(docs/legacy/ROADMAP.md, Sprint 7 — "SQLite persistence").

SQLModel over raw sqlite3 or a heavier ORM: it pairs naturally with
FastAPI's existing Pydantic models (`src/api/schemas.py`) rather than
hand-rolling a second validation layer.

Tables `generations`, `evaluations` and `chunk_judgments` belonged to the
removed local generation and judges; an existing dev DB keeps them
untouched, no longer read or written.

## Known limitation: chunk text is not snapshotted

`retrieved_chunks` stores only `chunk_id`, `rank`, and `score` per turn —
never the chunk's text/work_id/section_path. If the corpus is later
reindexed, a historical turn's chunk references could point to content
that has since changed. `GET /turns/{id}` re-fetches chunk
content live from Qdrant by `chunk_id` when they need it
(`src/api/converters.py:fetch_chunk_input`) rather than reading a stored
snapshot. Accepted as a known limitation for this single-user local demo —
snapshotting full chunk text for every turn is unnecessary storage cost
here, not solved on this branch.

## Table <-> class naming

Table names are explicit (`__tablename__`) to match the plural names in
the schema design (docs/legacy/ROADMAP.md) rather than SQLModel's default
lowercased-singular-class-name convention.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Conversation(SQLModel, table=True):
    __tablename__ = "conversations"

    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=_utcnow)
    # Sprint 8 (frontend) addition: an explicit rename overrides the
    # sidebar's default first-query-derived title. None until the user
    # renames the conversation.
    title: str | None = Field(default=None)


class ChatMessageRow(SQLModel, table=True):
    """One message of a thread of the chat (src/api/chat.py), in the form the browser shows it. A
    conversation without one is a search. `trace_id` names the inquiry a message of the agent
    tells: it sits here and not on the conversation, which may hold several inquiries. The trace
    itself is a file of its own (src/trace/store.py), never deleted with the thread."""

    __tablename__ = "chat_messages"

    conversation_id: int = Field(foreign_key="conversations.id", primary_key=True)
    rank: int = Field(primary_key=True)
    id: str
    role: str
    status: str | None = Field(default=None)
    parts: list[dict] = Field(sa_column=Column(JSON, nullable=False))
    trace_id: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=_utcnow)


class Turn(SQLModel, table=True):
    __tablename__ = "turns"

    id: int | None = Field(default=None, primary_key=True)
    conversation_id: int = Field(foreign_key="conversations.id", index=True)
    query: str
    created_at: datetime = Field(default_factory=_utcnow)
    # docs/legacy/ROADMAP.md, Sprint 12 filter UI: the work_ids/date_range filter
    # actually applied to this turn's /retrieve call, persisted at turn
    # creation (`persistence.create_turn`, before retrieval itself even
    # runs) so a reloaded page (`GET /turns/{id}`) can reconstruct and
    # display it instead of losing it the moment the live session that
    # submitted it is gone. Both nullable, and both default to None —
    # matching /retrieve's own "omitted parameter = no filter" contract
    # exactly, never an explicit "all 8 works"/"full span" default.
    # `date_range` is stored as a plain JSON dict ({start, end, mode}) since
    # SQLModel/SQLAlchemy's JSON column type needs a JSON-serializable
    # value, not a nested Pydantic model — `src/api/schemas.py`'s
    # `DateRange` re-validates it on the way back out.
    work_ids: list[str] | None = Field(default=None, sa_column=Column(JSON))
    date_range: dict | None = Field(default=None, sa_column=Column(JSON))
    # Chunk-neighbor-persistence fix (docs/legacy/ROADMAP.md): which of this
    # turn's retrieved chunks are currently included, as chosen in the
    # chunk rail (frontend/src/state/turnUi.tsx's `included` map) — `None`
    # means never customized, in which case the client falls back to its
    # own default (top `DEFAULT_INCLUDED_COUNT` by rank), same contract as
    # `work_ids`/`date_range` above. Set wholesale via
    # `POST /turns/{id}/included-chunks` (`persistence.
    # set_included_chunk_ids`), not accumulated — the client always sends
    # its full current included set, not a delta.
    included_chunk_ids: list[str] | None = Field(default=None, sa_column=Column(JSON))


class RetrievedChunkRow(SQLModel, table=True):
    """One row per chunk `/retrieve` returned for a turn. Composite primary
    key (turn_id, chunk_id); written once, at turn creation
    (`src/api/persistence.py:save_retrieved_chunks`)."""

    __tablename__ = "retrieved_chunks"

    turn_id: int = Field(foreign_key="turns.id", primary_key=True)
    chunk_id: str = Field(primary_key=True)
    rank: int
    score: float


class IncludedNeighborChunkRow(SQLModel, table=True):
    """One row per manually-included neighbor chunk (docs/legacy/ROADMAP.md,
    chunk-neighbor-persistence fix) — mirrors frontend/src/state/turnUi.tsx's
    `neighbors` map exactly: composite primary key (turn_id, chunk_id), and
    a row's mere presence *is* its inclusion state (no separate boolean,
    unlike `included_chunk_ids` above which lists explicit true/false over
    the retrieved set). Only `chunk_id` is stored, not chunk content — like
    `RetrievedChunkRow`, full text/work_id/paragraph_ids is re-fetched live
    from Qdrant by `GET /turns/{id}` (`src/api/converters.py:
    fetch_chunk_summary`) rather than snapshotted, same accepted
    reindex-gap limitation `src/api/models.py`'s module docstring already
    documents. Replaced wholesale via `POST /turns/{id}/neighbor-chunks`
    (`persistence.set_neighbor_chunk_ids`) — mirrors
    `save_retrieved_chunks`'s own "client always sends its full current
    set" contract, not an incremental upsert."""

    __tablename__ = "included_neighbor_chunks"

    turn_id: int = Field(foreign_key="turns.id", primary_key=True)
    chunk_id: str = Field(primary_key=True)
