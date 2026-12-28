"""Session operations on the conversations and their messages, for `src/api/main.py` and
`src/api/chat.py`. An unknown conversation raises `HTTPException(404)` from here.
"""

from __future__ import annotations

from fastapi import HTTPException
from sqlmodel import Session, select

from src.api.models import ChatMessageRow, Conversation


def get_conversation_or_404(session: Session, conversation_id: int) -> Conversation:
    conversation = session.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail=f"conversation_id {conversation_id} not found")
    return conversation


def list_conversations(session: Session) -> list[Conversation]:
    """Newest first. A conversation without a message is a search of the former interface: the
    chat cannot open it."""
    threads = select(ChatMessageRow.conversation_id)
    return list(
        session.exec(
            select(Conversation)
            .where(Conversation.id.in_(threads))
            .order_by(Conversation.id.desc())
        ).all()
    )


def get_first_message(session: Session, conversation_id: int) -> str | None:
    """The question that opened a thread of the chat, or None when it has no message."""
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
    """Writes messages from the rank `first` on, over what they were. Each keeps the date of its
    first writing: a thread is written again when it is found interrupted."""
    for rank, message in enumerate(messages, first):
        row = ChatMessageRow(conversation_id=conversation_id, rank=rank, **message)
        if known := session.get(ChatMessageRow, (conversation_id, rank)):
            row.created_at = known.created_at
        session.merge(row)
    session.commit()


def rename_conversation(session: Session, conversation_id: int, title: str) -> Conversation:
    conversation = get_conversation_or_404(session, conversation_id)
    conversation.title = title
    session.add(conversation)
    session.commit()
    session.refresh(conversation)
    return conversation


def delete_conversation(session: Session, conversation_id: int) -> None:
    """With its messages, removed by hand: SQLite does not cascade here (`src/api/db.py`)."""
    conversation = get_conversation_or_404(session, conversation_id)
    for message in session.exec(
        select(ChatMessageRow).where(ChatMessageRow.conversation_id == conversation_id)
    ).all():
        session.delete(message)
    session.delete(conversation)
    session.commit()
