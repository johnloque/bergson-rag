"""HTTP API of the interface: the threads of the chat (`src/api/chat.py`), the traces of the
inquiries (`src/api/traces.py`), the lexical analyses (`src/api/lexicon.py`), and here the list of
the conversations, kept in SQLite (`src/api/models.py`, `src/api/db.py`) through
`src/api/persistence.py`. The search itself is served to the agent by the MCP server
(`src/mcp_server/main.py`), not here.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session

from src.api import persistence
from src.api.agent import ClaudeCode
from src.api.chat import end_run
from src.api.chat import router as chat_router
from src.api.db import get_session
from src.api.guard import sweep
from src.api.lexicon import router as lexicon_router
from src.api.models import Conversation
from src.api.schemas import (
    ConversationListResponse,
    ConversationSummaryOut,
    RenameConversationRequest,
)
from src.api.traces import router as traces_router

# Sprint 8's frontend (a separate, later branch, docs/legacy/ROADMAP.md) is a Vite
# dev server on this default port. Always allowed, regardless of
# CORS_ORIGINS below, so a locally-run `npm run dev` keeps working against
# either a host-native or a dockerized api.
FRONTEND_DEV_ORIGIN = "http://localhost:5173"

# Sprint 9 (docs/legacy/ROADMAP.md): the dockerized frontend is a separate origin
# (nginx on its own mapped port, e.g. http://localhost:3000) the browser
# actually loads the app from -- not a container-to-container address, and
# not knowable at import time the way FRONTEND_DEV_ORIGIN is, since the
# host port is a docker-compose.yml choice. Comma-separated, additive to
# FRONTEND_DEV_ORIGIN.
_EXTRA_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()]


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    sweep(ClaudeCode().home)  # an inquiry whose server and guard were both killed
    yield


app = FastAPI(title="bergson-rag API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_DEV_ORIGIN, *_EXTRA_ORIGINS],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(traces_router)
app.include_router(lexicon_router)
app.include_router(chat_router)


def _summary(session: Session, conversation: Conversation) -> ConversationSummaryOut:
    return ConversationSummaryOut(
        conversation_id=conversation.id,
        created_at=conversation.created_at,
        title=conversation.title,
        first_query=persistence.get_first_message(session, conversation.id),
    )


@app.get("/conversations", response_model=ConversationListResponse)
def list_conversations(session: Session = Depends(get_session)) -> ConversationListResponse:
    """Newest first, for the sidebar and the way back into the app."""
    conversations = persistence.list_conversations(session)
    return ConversationListResponse(conversations=[_summary(session, c) for c in conversations])


@app.patch("/conversations/{conversation_id}", response_model=ConversationSummaryOut)
def rename_conversation(
    conversation_id: int, body: RenameConversationRequest, session: Session = Depends(get_session)
) -> ConversationSummaryOut:
    """404 if `conversation_id` is unknown."""
    conversation = persistence.rename_conversation(session, conversation_id, body.title)
    return _summary(session, conversation)


@app.delete("/conversations/{conversation_id}", status_code=204, dependencies=[Depends(end_run)])
def delete_conversation(conversation_id: int, session: Session = Depends(get_session)) -> None:
    """With its messages. 404 if `conversation_id` is unknown. An inquiry in progress in it is
    stopped first; its trace stays."""
    persistence.delete_conversation(session, conversation_id)
