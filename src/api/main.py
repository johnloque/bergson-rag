"""HTTP API of the interface: the threads of the chat (`src/api/chat.py`), the traces of the
inquiries (`src/api/traces.py`), the lexical analyses (`src/api/lexicon.py`), the figures of the use
of the tool (`src/api/monitoring.py`), what Claude makes of them (`src/api/commentary.py`), and here
the list of the conversations, kept in SQLite (`src/api/models.py`, `src/api/db.py`) through
`src/api/persistence.py`. The search itself is served
to the agent by the MCP server (`src/mcp_server/main.py`), not here.
"""

from __future__ import annotations

import mimetypes
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlmodel import Session
from starlette.middleware.trustedhost import TrustedHostMiddleware

from src.api import persistence
from src.api.agent import ClaudeCode
from src.api.chat import end_run
from src.api.chat import router as chat_router
from src.api.commentary import router as commentary_router
from src.api.db import get_session
from src.api.guard import sweep
from src.api.lexicon import router as lexicon_router
from src.api.models import Conversation
from src.api.monitoring import router as monitoring_router
from src.api.schemas import (
    ConversationListResponse,
    ConversationSummaryOut,
    RenameConversationRequest,
)
from src.api.traces import router as traces_router

# The page is served from here (BERGSON_PAGE), so from the same origin. These are for the page
# under development, `npm run dev`, on its usual port or on those of CORS_ORIGINS, comma-separated.
FRONTEND_DEV_ORIGIN = "http://localhost:5173"
_EXTRA_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()]
# The page already built, set by bergson.py
PAGE_VARIABLE = "BERGSON_PAGE"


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
app.include_router(monitoring_router)
app.include_router(commentary_router)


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


def serve_page(app: FastAPI, folder: Path) -> None:
    """The built page, on the address of the API. A path that is neither a route above nor a file is
    one of the page's own (/c/3): it gets the page, which finds its way. Only a browser that asked
    for this computer by name is answered: a site that would point its own name here is not, and an
    inquiry costs."""
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    root = folder.resolve()
    # Windows takes the types from its registry, where a script may be plain text: not run then
    mimetypes.add_type("text/javascript", ".js")
    mimetypes.add_type("text/css", ".css")

    @app.get("/{path:path}", include_in_schema=False)
    def page(path: str) -> FileResponse:
        file = (root / path).resolve()
        if not file.is_relative_to(root):
            raise HTTPException(404)
        if file.is_file():
            return FileResponse(file)
        if path.startswith("assets/"):
            raise HTTPException(404)
        # Never kept by the browser: after an update it would ask for files that are gone
        return FileResponse(root / "index.html", headers={"Cache-Control": "no-cache"})


if os.environ.get(PAGE_VARIABLE):
    serve_page(app, Path(os.environ[PAGE_VARIABLE]))
