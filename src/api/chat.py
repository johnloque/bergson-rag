"""The chat (task-replace-the-chat-shell-with-assistant-ui). No agent answers yet: the recorded
session of one is replayed at its own pace to assistant-ui, with no model and no cost.

The server owns the thread, a conversation with messages (`chat_messages`). A run goes on whether or
not a browser listens; its bytes are kept, so that a page opened again replays them and follows.
Stopping and remarks are requests of their own: closing the stream stops nothing.

Messages are saved as the run goes. The run itself is in memory, for one process: when the server
stops, the inquiry is over, and does not start again by itself, since a real one would cost.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from assistant_stream import RunController, create_run
from assistant_stream.resumable import (
    create_in_memory_resumable_stream_store,
    create_resumable_stream_context,
)
from assistant_stream.serialization import AssistantTransportEncoder
from assistant_stream.serialization.heartbeat import SSE_HEARTBEAT_LINE, add_keepalive
from assistant_stream.state_proxy import StateProxyJSONEncoder
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import Engine
from sqlmodel import Session

from src.api import persistence
from src.api.db import get_engine
from src.api.models import Conversation
from src.api.reflection import Reflection, blocks

router = APIRouter(prefix="/chat", tags=["chat"])

SESSION_VARIABLE = "BERGSON_REPLAY_SESSION"
# Shorter than the 60 s after which common proxies cut a silent response; C09 is silent for 58 s.
KEEPALIVE_SECONDS = 15
WORDS_PER_SECOND = 40
# While the answer is written, which changes it at each word.
SAVE_EVERY_SECONDS = 1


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
    speed: float = Field(default=1, gt=0)


@dataclass
class Run:
    stream_id: str = field(default_factory=lambda: uuid4().hex)
    stopped: bool = False
    remarks: list[UserMessage] = field(default_factory=list)
    signal: asyncio.Event = field(default_factory=asyncio.Event)
    done: asyncio.Event = field(default_factory=asyncio.Event)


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
        raise HTTPException(503, f"{SESSION_VARIABLE} does not name a recorded session") from error


def schedule(transcript: list[dict]) -> list[tuple[float, dict]]:
    """The blocks of the session, each with its time in seconds from the first."""
    timed = [
        (datetime.fromisoformat(event["timestamp"]), block)
        for event in transcript
        for block in blocks(event)
    ]
    return [((at - timed[0][0]).total_seconds(), block) for at, block in timed]


class Replay:
    """Writes one run into the state of the thread. `save` keeps the messages from a rank on."""

    def __init__(
        self,
        controller: RunController,
        run: Run,
        thread: list[dict],
        save: Callable[[list[dict], int], None],
    ) -> None:
        self.controller, self.run, self.thread, self._save = controller, run, thread, save
        self.first, self.saved_at = len(thread), 0.0

    @property
    def messages(self) -> Any:
        return self.controller.state["messages"]

    def save(self) -> None:
        plain = json.loads(json.dumps(self.messages, cls=StateProxyJSONEncoder))
        self._save(plain[self.first :], self.first)
        self.saved_at = asyncio.get_running_loop().time()

    def open_message(self, trace_id: str | None = None) -> None:
        self.messages.append(
            {
                "id": uuid4().hex,
                "role": "assistant",
                "status": "running",
                "parts": [],
                "trace_id": trace_id,
            }
        )

    def take_remarks(self) -> None:
        """A remark closes the current message, and the inquiry goes on under it. What an agent
        would make of it is out of the trial."""
        remarks, self.run.remarks = self.run.remarks, []
        for remark in remarks:
            trace_id = self.messages[-1]["trace_id"]
            self.messages[-1]["status"] = "complete"
            self.messages.append(remark.model_dump())
            self.open_message(trace_id)
        if remarks:
            self.save()

    async def until(self, instant: float) -> bool:
        """Waits, taking remarks on the way. False when the run is stopped."""
        clock = asyncio.get_running_loop()
        while True:
            if self.run.signal.is_set():
                self.run.signal.clear()
                if self.run.stopped:
                    return False
                self.take_remarks()
            left = instant - clock.time()
            if left <= 0:
                return True
            try:
                await asyncio.wait_for(self.run.signal.wait(), left)
            except TimeoutError:
                return True

    async def play(
        self, reflection: Reflection, events: list[tuple[float, dict]], speed: float
    ) -> None:
        clock = asyncio.get_running_loop()
        start = clock.time()
        for at, block in events:
            if not await self.until(start + at / speed):
                return
            reflection.read(block)
            if self.messages[-1]["trace_id"] != reflection.trace_id:
                self.messages[-1]["trace_id"] = reflection.trace_id
            self.save()
            if reflection.answer is not None:
                break
        # The session gives the answer in one piece: its pace is made up.
        words = re.findall(r"\S+\s*", reflection.answer or "")
        start = clock.time()
        for n, word in enumerate(words):
            if not await self.until(start + n / WORDS_PER_SECOND / speed):
                return
            parts = self.messages[-1]["parts"]
            if len(parts) and parts[-1]["type"] == "text":
                parts[-1]["text"] += word
            else:
                parts.append({"type": "text", "text": word})
            if clock.time() - self.saved_at >= SAVE_EVERY_SECONDS:
                self.save()

    async def record(self, events: list[tuple[float, dict]], speed: float) -> None:
        # The whole state first: a page that knows nothing can start from these bytes.
        self.controller.state = {"messages": self.thread}
        self.open_message()
        self.save()
        reflection = Reflection(self.messages)
        status = "failed"
        try:
            await self.play(reflection, events, speed)
            status = "stopped" if self.run.stopped else "complete"
        except asyncio.CancelledError:  # the server is stopping
            status = "interrupted"
            raise
        finally:
            reflection.interrupt()
            self.messages[-1]["status"] = status
            self.save()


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
        for part in message["parts"]:
            questions = part["data"]["questions"] if part["type"] == "data" else ()
            for step in (step for question in questions for step in question["steps"]):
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
    transcript: list[dict],
) -> AsyncIterator[bytes]:
    """Saves what was sent, with what `session` holds, and starts the run, which goes on whoever
    reads its bytes."""
    events, engine = schedule(transcript), session.get_bind()

    def save(messages: list[dict], first: int) -> None:
        with Session(engine) as database:
            persistence.save_chat_messages(database, conversation_id, messages, first)

    sent = [command.message.model_dump() for command in body.commands]
    persistence.save_chat_messages(session, conversation_id, sent, len(before))
    run = runs[conversation_id] = Run()

    async def record(controller: RunController) -> None:
        try:
            await Replay(controller, run, [*before, *sent], save).record(events, body.speed)
        finally:
            del runs[conversation_id]
            run.done.set()

    async def frames() -> AsyncIterator[bytes]:
        async for frame in AssistantTransportEncoder().encode_stream(create_run(record)):
            yield frame.encode()

    return await streams.run(run.stream_id, frames)


@router.get("")
def read_chat() -> dict:
    """Whether a message can be answered: until an agent does it, a session must be there."""
    return {"available": Path(os.environ.get(SESSION_VARIABLE) or "/nowhere").is_file()}


@router.post("", status_code=201)
async def open_thread(
    body: SendRequest,
    transcript: list[dict] = Depends(get_transcript),
    engine: Engine = Depends(get_engine),
) -> dict:
    """A new thread with its first message. Its run is read from /resume."""
    with Session(engine) as session:
        conversation = Conversation()
        session.add(conversation)
        session.flush()  # committed with its message: without one it would be a search
        conversation_id = conversation.id
        await _start(session, conversation_id, [], body, transcript)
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


@router.post("/{conversation_id}/send")
async def send(
    conversation_id: int,
    body: SendRequest,
    transcript: list[dict] = Depends(get_transcript),
    engine: Engine = Depends(get_engine),
) -> StreamingResponse:
    if conversation_id in runs:
        raise HTTPException(409, "a run is in progress")
    before = _thread(engine, conversation_id)
    if not before:
        raise HTTPException(409, "this conversation is a search")
    with Session(engine) as session:
        return _response(await _start(session, conversation_id, before, body, transcript))


@router.post("/{conversation_id}/resume")
async def resume(conversation_id: int) -> StreamingResponse:
    body = await streams.resume(_active(conversation_id).stream_id)
    if body is None:
        raise HTTPException(404, "the stream has expired")
    return _response(body)


async def end_run(conversation_id: int) -> None:
    """Ends the run of a conversation, if there is one, and waits for its last save."""
    if run := runs.get(conversation_id):
        run.stopped = True
        run.signal.set()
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
    run.remarks.append(message)
    run.signal.set()
