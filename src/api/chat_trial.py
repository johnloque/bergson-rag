"""Streaming trial (task-replace-the-chat-shell-with-assistant-ui, step 1): a recorded inquiry is
replayed at its own pace to assistant-ui, with no agent, no model and no cost.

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

from src.api.traces import get_trace_store
from src.trace.store import JsonTraceStore

router = APIRouter(prefix="/chat-trial", tags=["chat-trial"])

TRACE_VARIABLE = "BERGSON_REPLAY_TRACE"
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


def get_replayed_trace(store: JsonTraceStore = Depends(get_trace_store)) -> dict:
    trace_id = os.environ.get(TRACE_VARIABLE, "")
    try:
        return store.load(trace_id)
    except KeyError as error:
        raise HTTPException(503, f"{TRACE_VARIABLE} does not name a recorded trace") from error


def schedule(trace: dict) -> list[tuple[float, str, Any]]:
    """What the replay shows, and when, in seconds from the start of the recorded inquiry. The
    trace times its calls and its end only: the pace of the answer is made up."""
    start = datetime.fromisoformat(trace["created"])
    questions = {q["id"]: q["text"] for q in trace["questions"]}
    events: list[tuple[float, str, Any]] = []
    last = 0.0
    for call in trace["calls"]:
        at = (datetime.fromisoformat(call["time"]) - start).total_seconds()
        over = at + (call.get("ms") or 0) / 1000
        step = {
            "id": call["id"],
            "tool": call["tool"],
            "args": {"arguments": call["arguments"], "question": questions.get(call["question"])},
        }
        events.append((at, "call", step))
        events.append((over, "result", {"id": call["id"], "passages": len(call["returned"] or ())}))
        last = max(last, over)
    if stop := trace.get("stop"):
        if stop.get("time"):
            ended = (datetime.fromisoformat(stop["time"]) - start).total_seconds()
            last = max(last, ended)
    parts = (trace.get("answer") or {}).get("parts", [])
    words = re.findall(r"\S+\s*", "\n\n".join(p["text"] for p in parts))
    events += [(last + n / WORDS_PER_SECOND, "text", word) for n, word in enumerate(words)]
    return sorted(events, key=lambda event: event[0])  # stable: a call stays before its result


class Replay:
    """Writes one run into the state of the thread."""

    def __init__(self, controller: RunController, thread: Thread, run: Run) -> None:
        self.controller, self.thread, self.run = controller, thread, run
        # The calls in progress, by place: a remark may have closed the message that holds them.
        self.calls: dict[str, tuple[int, int]] = {}

    @property
    def messages(self) -> Any:
        return self.controller.state["messages"]

    def answer(self) -> None:
        self.messages.append(
            {"id": uuid4().hex, "role": "assistant", "status": "running", "parts": []}
        )

    def add_text(self, text: str) -> None:
        parts = self.messages[-1]["parts"]
        if len(parts) and parts[-1]["type"] == "text":
            parts[-1]["text"] += text
        else:
            parts.append({"type": "text", "text": text})

    def take_remarks(self) -> None:
        """A remark closes the current message, and the inquiry goes on under it. What an agent
        would make of it is out of the trial."""
        remarks, self.run.remarks = self.run.remarks, []
        for remark in remarks:
            self.messages[-1]["status"] = "complete"
            self.messages.append(remark.model_dump())
            self.answer()

    def apply(self, kind: str, value: Any) -> None:
        if kind == "text":
            self.add_text(value)
        elif kind == "call":
            parts = self.messages[-1]["parts"]
            parts.append(
                {
                    "type": "tool-call",
                    "toolCallId": f"{self.run.stream_id}-{value['id']}",
                    "toolName": value["tool"],
                    "args": value["args"],
                }
            )
            self.calls[value["id"]] = (len(self.messages) - 1, len(parts) - 1)
        else:
            self.close(value["id"], {"passages": value["passages"]})

    def close(self, call_id: str, result: dict) -> None:
        message, part = self.calls.pop(call_id)
        self.messages[message]["parts"][part]["result"] = result

    async def play(self, events: list[tuple[float, str, Any]], speed: float) -> None:
        clock = asyncio.get_running_loop()
        start = clock.time()
        for at, kind, value in events:
            while True:
                if self.run.signal.is_set():
                    self.run.signal.clear()
                    if self.run.stopped:
                        return
                    self.take_remarks()
                left = start + at / speed - clock.time()
                if left <= 0:
                    break
                try:
                    await asyncio.wait_for(self.run.signal.wait(), left)
                except TimeoutError:
                    break
            self.apply(kind, value)

    async def record(
        self, sent: list[UserMessage], events: list[tuple[float, str, Any]], speed: float
    ) -> None:
        # The whole state first: a page that knows nothing can start from these bytes.
        self.controller.state = self.thread.state
        for message in sent:
            self.messages.append(message.model_dump())
        self.answer()
        status = "failed"
        try:
            await self.play(events, speed)
            status = "stopped" if self.run.stopped else "complete"
        finally:
            for call_id in list(self.calls):
                self.close(call_id, {"interrupted": True})
            self.messages[-1]["status"] = status
            self.thread.state = json.loads(
                json.dumps(self.controller.state, cls=StateProxyJSONEncoder)
            )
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
    thread_id: str, body: SendRequest, trace: dict = Depends(get_replayed_trace)
) -> StreamingResponse:
    thread = threads.setdefault(thread_id, Thread())
    if thread.run is not None and not thread.run.done.is_set():
        raise HTTPException(409, "a run is in progress")
    if not body.commands:
        raise HTTPException(422, "nothing was sent")
    run = thread.run = Run()
    events = schedule(trace)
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
