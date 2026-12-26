"""The chat (task-replace-the-chat-shell-with-assistant-ui). What answers is named by
`BERGSON_CHAT_ENGINE`, and never changed for another: `claude`, the user's own Claude Code
(src/api/agent.py), or `replay`, a recorded session with no model and no cost.

The server owns the thread, a conversation with messages (`chat_messages`). A run goes on whether or
not a browser listens; its bytes are kept, so that a page opened again replays them and follows.
Stopping and remarks are requests of their own: closing the stream stops nothing.

Messages are saved as the run goes. The run itself is in memory, for one process: when the server
stops, the inquiry is over, and does not start again by itself, since it costs.
"""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Literal
from uuid import uuid4

from assistant_stream import RunController, create_run
from assistant_stream.resumable import (
    create_in_memory_resumable_stream_store,
    create_resumable_stream_context,
)
from assistant_stream.serialization import AssistantTransportEncoder
from assistant_stream.serialization.heartbeat import SSE_HEARTBEAT_LINE, add_keepalive
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from qdrant_client import QdrantClient
from sqlalchemy import Engine
from sqlmodel import Session

from src.api import persistence
from src.api.agent import ClaudeCode
from src.api.db import get_engine
from src.api.dependencies import get_qdrant_client
from src.api.models import Conversation
from src.api.runs import Live, Replay, Run, part
from src.api.schemas import PassageMark, TracePassageText
from src.api.traces import passage_text
from src.trace.citations import find_citations, locate_citation

router = APIRouter(prefix="/chat", tags=["chat"])

ENGINE_VARIABLE = "BERGSON_CHAT_ENGINE"
SESSION_VARIABLE = "BERGSON_REPLAY_SESSION"
# Shorter than the 60 s after which common proxies cut a silent response; C09 is silent for 58 s.
KEEPALIVE_SECONDS = 15


class Part(BaseModel):
    type: Literal["text"]
    text: str


class UserMessage(BaseModel):
    id: str
    role: Literal["user"]
    parts: list[Part] = Field(min_length=1)


class AddMessage(BaseModel):
    type: Literal["add-message"]
    message: UserMessage


class SendRequest(BaseModel):
    """What the runtime of assistant-ui posts; the state it also sends is not read."""

    commands: list[AddMessage] = Field(min_length=1)
    # Of a replay
    speed: float = Field(default=1, gt=0)


# By conversation, and only while they go on.
runs: dict[int, Run] = {}
streams = create_resumable_stream_context(
    store=create_in_memory_resumable_stream_store(), ttl_ms=60 * 60 * 1000
)


def get_transcript() -> list[dict]:
    """The transcript kept by eval/scripts/run_harness.py. It holds passages: never committed."""
    try:
        path = Path(os.environ[SESSION_VARIABLE])
        return json.loads(path.read_text(encoding="utf-8"))["transcript"]
    except (KeyError, OSError, json.JSONDecodeError) as error:
        raise HTTPException(503, "no_session") from error


# What answers: a recorded session, or Claude Code.
Answerer = list[dict] | ClaudeCode


def get_answerer() -> Answerer:
    """Refuses with a code the page words: nothing is saved nor spent before that."""
    engine = os.environ.get(ENGINE_VARIABLE)
    if engine == "replay":
        return get_transcript()
    if engine != "claude":
        raise HTTPException(503, "no_engine")
    settings = ClaudeCode()
    if problem := settings.problem():
        raise HTTPException(503, problem)
    return settings


def _response(body: AsyncIterator[bytes]) -> StreamingResponse:
    kept_alive = add_keepalive(body, KEEPALIVE_SECONDS, SSE_HEARTBEAT_LINE.encode())
    return StreamingResponse(
        kept_alive, media_type="text/event-stream", headers={"Cache-Control": "no-cache"}
    )


def _active(conversation_id: int) -> Run:
    if conversation_id not in runs:
        raise HTTPException(409, "no run in progress")
    return runs[conversation_id]


def _interrupted(messages: list[dict]) -> list[dict]:
    """The same messages, once the server that was writing them has stopped."""
    for message in messages:
        told = part(message, "reflection") or {"questions": ()}
        for question in told["questions"]:
            for step in question["steps"]:
                step["outcome"] = step["outcome"] or {"interrupted": True}
    messages[-1]["status"] = "interrupted"
    return messages


def _thread(engine: Engine, conversation_id: int) -> list[dict]:
    """Empty when the conversation is a search; 404 when there is none."""
    with Session(engine) as session:
        persistence.get_conversation_or_404(session, conversation_id)
        messages = persistence.get_chat_messages(session, conversation_id)
        # Cut before the agent opened its message, or in the middle of it
        cut = messages and messages[-1].get("status", "running") == "running"
        if cut and conversation_id not in runs:
            if messages[-1]["role"] == "user":
                answer = {"id": uuid4().hex, "role": "assistant", "parts": [], "trace_id": None}
                messages.append(answer)
            persistence.save_chat_messages(session, conversation_id, _interrupted(messages))
        return messages


async def _start(
    session: Session,
    conversation_id: int,
    before: list[dict],
    body: SendRequest,
    answerer: Answerer,
) -> AsyncIterator[bytes]:
    """Saves what was sent, with what `session` holds, and starts the run, which goes on whoever
    reads its bytes."""
    engine, live = session.get_bind(), isinstance(answerer, ClaudeCode)
    if live and any(run.engine == "claude" for run in runs.values()):
        raise HTTPException(503, "busy")

    def save(messages: list[dict], first: int) -> None:
        with Session(engine) as database:
            persistence.save_chat_messages(database, conversation_id, messages, first)

    sent = [command.message.model_dump() for command in body.commands]
    persistence.save_chat_messages(session, conversation_id, sent, len(before))
    run = runs[conversation_id] = Run("claude" if live else "replay")

    async def record(controller: RunController) -> None:
        try:
            given = controller, run, [*before, *sent], save
            if live:
                await Live(*given, settings=answerer).record()
            else:
                await Replay(*given, transcript=answerer, speed=body.speed).record()
        finally:
            del runs[conversation_id]
            run.done.set()

    async def frames() -> AsyncIterator[bytes]:
        async for frame in AssistantTransportEncoder().encode_stream(create_run(record)):
            yield frame.encode()

    return await streams.run(run.stream_id, frames)


@router.get("")
def read_chat() -> dict:
    """What answers a message, and what keeps it from answering now."""
    engine = os.environ.get(ENGINE_VARIABLE)
    try:
        get_answerer()
    except HTTPException as refused:
        problem = refused.detail
    else:
        problem = None
    model = ClaudeCode().model if engine == "claude" else None
    return {"engine": engine, "model": model, "problem": problem}


@router.post("", status_code=201)
async def open_thread(
    body: SendRequest,
    answerer: Answerer = Depends(get_answerer),
    engine: Engine = Depends(get_engine),
) -> dict:
    """A new thread with its first message. Its run is read from /resume."""
    with Session(engine) as session:
        conversation = Conversation()
        session.add(conversation)
        session.flush()  # committed with its message: without one it would be a search
        conversation_id = conversation.id
        await _start(session, conversation_id, [], body, answerer)
    return {"conversation_id": conversation_id}


@router.get("/{conversation_id}")
async def read_thread(conversation_id: int, engine: Engine = Depends(get_engine)) -> dict:
    """While a run is in progress, its state is read from /resume."""
    messages = _thread(engine, conversation_id)
    return {
        "kind": "chat" if messages else "search",
        "running": conversation_id in runs,
        "state": {"messages": messages},
    }


@router.get("/{conversation_id}/passages/{passage_id}", response_model=TracePassageText)
def read_passage(
    conversation_id: int,
    passage_id: str,
    engine: Engine = Depends(get_engine),
    client: QdrantClient = Depends(get_qdrant_client),
) -> TracePassageText:
    """The whole text of a passage, with the places of what the answers of the thread quote from
    it: for an answer that comes from no trace."""
    said = [
        p["text"]
        for message in _thread(engine, conversation_id)
        if message["role"] == "assistant"
        for p in message["parts"]
        if p["type"] == "text"
    ]
    text = passage_text(client, passage_id)
    citations, _ = find_citations(said, lambda id: text if id == passage_id else None)
    quotes = {c["quote"] for c in citations if "quote" in c}
    spans = sorted({span for quote in quotes for span in locate_citation(quote, text)})
    marks = [PassageMark(kind="answer", start=start, end=end) for start, end in spans]
    return TracePassageText(passage_id=passage_id, text=text, marks=marks)


@router.post("/{conversation_id}/send")
async def send(
    conversation_id: int,
    body: SendRequest,
    answerer: Answerer = Depends(get_answerer),
    engine: Engine = Depends(get_engine),
) -> StreamingResponse:
    if conversation_id in runs:
        raise HTTPException(409, "a run is in progress")
    before = _thread(engine, conversation_id)
    if not before:
        raise HTTPException(409, "this conversation is a search")
    with Session(engine) as session:
        return _response(await _start(session, conversation_id, before, body, answerer))


@router.post("/{conversation_id}/resume")
async def resume(conversation_id: int) -> StreamingResponse:
    body = await streams.resume(_active(conversation_id).stream_id)
    if body is None:
        raise HTTPException(404, "the stream has expired")
    return _response(body)


async def end_run(conversation_id: int) -> None:
    """Ends the run of a conversation, if there is one, and waits for its last save."""
    if run := runs.get(conversation_id):
        run.stop()
        await run.done.wait()


@router.post("/{conversation_id}/stop")
async def stop(conversation_id: int, engine: Engine = Depends(get_engine)) -> dict:
    """Ends the run itself and answers with the thread as it stays."""
    _active(conversation_id)
    await end_run(conversation_id)
    return {"messages": _thread(engine, conversation_id)}


@router.post("/{conversation_id}/remarks", status_code=204)
async def remark(conversation_id: int, message: UserMessage) -> None:
    run = _active(conversation_id)
    if run.closed:
        raise HTTPException(409, "the run is ending")
    run.inbox.put_nowait(("remark", message.model_dump()))


@router.post("/{conversation_id}/decline")
def decline(conversation_id: int, engine: Engine = Depends(get_engine)) -> dict:
    """The user does not want the interrupted inquiry taken up again. Kept without calling the
    agent, who is told with the next message."""
    if conversation_id in runs:
        raise HTTPException(409, "a run is in progress")
    messages = _thread(engine, conversation_id)
    about = part(messages[-1], "run") if messages else None
    if not about or messages[-1].get("status") == "complete":
        raise HTTPException(409, "nothing to take up again")
    about["declined"] = True
    with Session(engine) as session:
        persistence.save_chat_messages(session, conversation_id, messages)
    return {"messages": messages}
