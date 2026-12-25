"""Trial of the chat (task-replace-the-chat-shell-with-assistant-ui): the recorded session of an
agent is replayed at its own pace to assistant-ui, with no agent, no model and no cost.

The server owns the thread. A run goes on whether or not a browser listens; its bytes are kept, so
that a page opened again replays them and follows. Stopping and remarks are requests of their own:
closing the stream stops nothing. Everything is in memory, for one process: enough for a trial.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from collections.abc import AsyncIterator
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

from src.api.reflection import Reflection, blocks

router = APIRouter(prefix="/chat-trial", tags=["chat-trial"])

SESSION_VARIABLE = "BERGSON_REPLAY_SESSION"
# Shorter than the 60 s after which common proxies cut a silent response; C09 is silent for 58 s.
KEEPALIVE_SECONDS = 15
WORDS_PER_SECOND = 40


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

    commands: list[AddMessage] = []
    speed: float = Field(default=1, gt=0)


@dataclass
class Run:
    stream_id: str = field(default_factory=lambda: uuid4().hex)
    stopped: bool = False
    remarks: list[UserMessage] = field(default_factory=list)
    signal: asyncio.Event = field(default_factory=asyncio.Event)
    done: asyncio.Event = field(default_factory=asyncio.Event)


@dataclass
class Thread:
    state: dict[str, Any] = field(default_factory=lambda: {"messages": []})
    run: Run | None = None


threads: dict[str, Thread] = {}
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
    """Writes one run into the state of the thread."""

    def __init__(self, controller: RunController, thread: Thread, run: Run) -> None:
        self.controller, self.thread, self.run = controller, thread, run

    @property
    def messages(self) -> Any:
        return self.controller.state["messages"]

    def open_message(self) -> None:
        self.messages.append(
            {"id": uuid4().hex, "role": "assistant", "status": "running", "parts": []}
        )

    def take_remarks(self) -> None:
        """A remark closes the current message, and the inquiry goes on under it. What an agent
        would make of it is out of the trial."""
        remarks, self.run.remarks = self.run.remarks, []
        for remark in remarks:
            self.messages[-1]["status"] = "complete"
            self.messages.append(remark.model_dump())
            self.open_message()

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

    async def record(
        self, sent: list[UserMessage], events: list[tuple[float, dict]], speed: float
    ) -> None:
        status = "failed"
        try:
            # The whole state first: a page that knows nothing can start from these bytes.
            self.controller.state = self.thread.state
            for message in sent:
                self.messages.append(message.model_dump())
            self.open_message()
            reflection = Reflection(self.messages)
            try:
                await self.play(reflection, events, speed)
                status = "stopped" if self.run.stopped else "complete"
            finally:
                reflection.interrupt()
                self.messages[-1]["status"] = status
                self.thread.state = json.loads(
                    json.dumps(self.controller.state, cls=StateProxyJSONEncoder)
                )
        finally:
            self.run.done.set()


def _response(body: AsyncIterator[bytes]) -> StreamingResponse:
    kept_alive = add_keepalive(body, KEEPALIVE_SECONDS, SSE_HEARTBEAT_LINE.encode())
    return StreamingResponse(
        kept_alive, media_type="text/event-stream", headers={"Cache-Control": "no-cache"}
    )


def _active(thread_id: str) -> Run:
    thread = threads.get(thread_id)
    if thread is None or thread.run is None or thread.run.done.is_set():
        raise HTTPException(409, "no run in progress")
    return thread.run


@router.get("/{thread_id}")
async def read_thread(thread_id: str) -> dict:
    """While a run is in progress, its state is read from /resume."""
    thread = threads.get(thread_id, Thread())
    running = thread.run is not None and not thread.run.done.is_set()
    return {"running": running, "state": thread.state}


@router.post("/{thread_id}/send")
async def send(
    thread_id: str, body: SendRequest, transcript: list[dict] = Depends(get_transcript)
) -> StreamingResponse:
    thread = threads.setdefault(thread_id, Thread())
    if thread.run is not None and not thread.run.done.is_set():
        raise HTTPException(409, "a run is in progress")
    if not body.commands:
        raise HTTPException(422, "nothing was sent")
    run = thread.run = Run()
    events = schedule(transcript)
    sent = [command.message for command in body.commands]

    async def record(controller: RunController) -> None:
        await Replay(controller, thread, run).record(sent, events, body.speed)

    async def frames() -> AsyncIterator[bytes]:
        async for frame in AssistantTransportEncoder().encode_stream(create_run(record)):
            yield frame.encode()

    return _response(await streams.run(run.stream_id, frames))


@router.post("/{thread_id}/resume")
async def resume(thread_id: str) -> StreamingResponse:
    body = await streams.resume(_active(thread_id).stream_id)
    if body is None:
        raise HTTPException(404, "the stream has expired")
    return _response(body)


@router.post("/{thread_id}/stop")
async def stop(thread_id: str) -> dict:
    """Ends the run itself and answers with the thread as it stays."""
    run = _active(thread_id)
    run.stopped = True
    run.signal.set()
    await run.done.wait()
    return threads[thread_id].state


@router.post("/{thread_id}/remarks", status_code=204)
async def remark(thread_id: str, message: UserMessage) -> None:
    run = _active(thread_id)
    run.remarks.append(message)
    run.signal.set()
