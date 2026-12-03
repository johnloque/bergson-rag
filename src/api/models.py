"""SQLModel table definitions for the Sprint 7b persistence layer
(docs/legacy/ROADMAP.md, Sprint 7 — "SQLite persistence").

SQLModel over raw sqlite3 or a heavier ORM: it pairs naturally with
FastAPI's existing Pydantic models (`src/api/schemas.py`) rather than
hand-rolling a second validation layer — same "reuse a fit-for-purpose
library" discipline as LiteLLM (`src/generation/generate.py`) or RAGAS
(`src/generation/faithfulness.py`).

## Known limitation: chunk text is not snapshotted

`retrieved_chunks` stores only `chunk_id`, `rank`, and `score` per turn —
never the chunk's text/work_id/section_path. If the corpus is later
reindexed, a historical turn's chunk references could point to content
that has since changed. `/evaluate` and `GET /turns/{id}` re-fetch chunk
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
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel

from src.generation.chunk_judgment import ChunkJudgment


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _prompts_used_field() -> Any:
    """`{prompt_id: {version, hash, custom[, library]}}` for the prompts the
    row's LLM calls used (refactor/prompts-to-files, docs/legacy/prompts.md).
    Nullable: rows written before that branch stay NULL — never backfilled,
    which would be a guess. Added to an existing dev DB by
    `src/api/db.py:_sync_additive_columns`."""
    return Field(default=None, sa_column=Column(JSON, nullable=True))


class Conversation(SQLModel, table=True):
    __tablename__ = "conversations"

    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=_utcnow)
    # Sprint 8 (frontend) addition: an explicit rename overrides the
    # sidebar's default first-query-derived title. None until the user
    # renames the conversation.
    title: str | None = Field(default=None)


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
    """One row per chunk shown to the user for a turn — from `/retrieve` or
    the chunks the client passed into `/generate`. Composite primary key
    (turn_id, chunk_id): a turn's chunk set is replaced wholesale on each
    `/generate` call against that turn (`src/api/persistence.py`), not
    accumulated, since a regeneration may curate a different chunk
    selection than the initial generation."""

    __tablename__ = "retrieved_chunks"

    turn_id: int = Field(foreign_key="turns.id", primary_key=True)
    chunk_id: str = Field(primary_key=True)
    rank: int
    score: float


class Generation(SQLModel, table=True):
    __tablename__ = "generations"

    id: int | None = Field(default=None, primary_key=True)
    turn_id: int = Field(foreign_key="turns.id", index=True)
    model: str
    chunk_ids: list[str] = Field(sa_column=Column(JSON))
    answer: str
    # Retrieval confidence tier (src.generation.signals.retrieval_confidence_tier),
    # computed server-side over the chunks actually passed into this
    # generation and persisted here — never trusted from the client
    # (docs/legacy/ROADMAP.md, the retrieval-confidence-split correction). The
    # user already saw this signal pre-generation via /confidence-preview;
    # it's persisted here purely so /evaluate can read it back to gate
    # `should_auto_expand` without recomputing it or re-trusting a
    # client-submitted chunk set.
    retrieval_confidence_tier: str
    # Snapshot of the chunk_judgments dict actually threaded into the
    # prompt for this generation (src/generation/prompt.py) — None when
    # none applied, distinct from an empty dict (see src/api/main.py's
    # /generate override-vs-auto-load rule).
    chunk_judgments_used: dict[str, ChunkJudgment] | None = Field(
        default=None, sa_column=Column(JSON)
    )
    prompts_used: dict | None = _prompts_used_field()
    created_at: datetime = Field(default_factory=_utcnow)


class Evaluation(SQLModel, table=True):
    __tablename__ = "evaluations"

    id: int | None = Field(default=None, primary_key=True)
    # unique=True (fix/answer-verification): one generation gets at most one
    # evaluation row. `/evaluate` (src/api/main.py) already checked for an
    # existing row before recomputing, and `save_evaluation`
    # (src/api/persistence.py) already re-checked before inserting, but
    # neither made that check-then-insert atomic — two genuinely concurrent
    # `/evaluate` calls for the same `generation_id` (FastAPI runs sync path
    # operations in a thread pool, so this isn't just a multi-process/
    # multi-tab scenario) could both pass the check before either committed,
    # leaving two rows. This constraint makes that impossible at the DB
    # level instead of best-effort at the application layer; the loser's
    # `IntegrityError` is caught in `save_evaluation` and turned into
    # "return the winner's row", not a 500. An already-existing dev DB
    # predating this column change is retrofitted by `src/api/db.py`'s
    # `_sync_unique_indexes` (`create_all()` alone won't add a constraint to
    # an already-created table, same limitation `_sync_additive_columns`
    # documents for columns).
    generation_id: int = Field(foreign_key="generations.id", index=True, unique=True)
    structural_flags: dict = Field(sa_column=Column(JSON))
    faithfulness_annotations: dict = Field(sa_column=Column(JSON))
    should_auto_expand: bool
    prompts_used: dict | None = _prompts_used_field()
    created_at: datetime = Field(default_factory=_utcnow)


class ChunkJudgmentRow(SQLModel, table=True):
    """Composite primary key (turn_id, chunk_id) — upsert semantics
    (`src/api/persistence.py:upsert_chunk_judgment`): a chunk judged twice
    in the same turn overwrites the existing row, never accumulates
    duplicates."""

    __tablename__ = "chunk_judgments"

    turn_id: int = Field(foreign_key="turns.id", primary_key=True)
    chunk_id: str = Field(primary_key=True)
    # ChunkJudgmentLabel (src/generation/chunk_judgment.py) is a Literal —
    # SQLModel's column-type inference doesn't handle Literal (only Enum),
    # so this is plain str; validity of the three label values is already
    # enforced upstream by judge_chunk's own response parsing
    # (src/generation/chunk_judge.py:_parse_response).
    label: str
    justification: str
    model: str
    prompts_used: dict | None = _prompts_used_field()
    created_at: datetime = Field(default_factory=_utcnow)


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
