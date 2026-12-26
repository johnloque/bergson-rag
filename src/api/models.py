"""Tables of the interface: the conversations and the messages of their threads.

An existing dev DB also holds the tables of removed features, no longer read or written:
`generations`, `evaluations`, `chunk_judgments` (local generation and judges), `turns`,
`retrieved_chunks`, `included_neighbor_chunks` (search without an agent). They are left as they are.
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
    # Given by the user; until then the sidebar shows the first question
    title: str | None = Field(default=None)


class ChatMessageRow(SQLModel, table=True):
    """One message of a thread of the chat (src/api/chat.py), in the form the browser shows it.
    `trace_id` names the inquiry a message of the agent tells: it sits here and not on the
    conversation, which may hold several inquiries. The trace itself is a file of its own
    (src/trace/store.py), never deleted with the thread."""

    __tablename__ = "chat_messages"

    conversation_id: int = Field(foreign_key="conversations.id", primary_key=True)
    rank: int = Field(primary_key=True)
    id: str
    role: str
    status: str | None = Field(default=None)
    parts: list[dict] = Field(sa_column=Column(JSON, nullable=False))
    trace_id: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=_utcnow)
