"""The streaming trial (src/api/chat_trial.py): an invented inquiry, replayed fast. The routes are
called as functions on one event loop, since a run must outlive the request that started it."""

from __future__ import annotations

import asyncio
import json

import pytest
from fastapi import HTTPException

from src.api import chat_trial as trial

TRACE = {
    "created": "2026-01-01T10:00:00+00:00",
    "questions": [{"id": "q0", "text": "Que montre le phare ?"}],
    "calls": [
        {"id": "c1", "question": "q0", "tool": "search", "arguments": {"query": "phare"},
         "time": "2026-01-01T10:00:02+00:00", "ms": 3000, "returned": ["p1", "p2"]},
        {"id": "c2", "question": "q0", "tool": "read_span", "arguments": {"passage_id": "p1"},
         "time": "2026-01-01T10:00:02+00:00", "ms": 5, "returned": ["p1"]},
    ],
    "stop": {"time": "2026-01-01T10:00:20+00:00"},
    "answer": {"parts": [{"text": "Le phare montre."}, {"text": "La côte."}]},
}  # fmt: skip


def message(text: str, id: str = "u1") -> dict:
    return {"id": id, "role": "user", "parts": [{"type": "text", "text": text}]}


def request(speed: float) -> trial.SendRequest:
    command = {"type": "add-message", "message": message("Que montre le phare ?")}
    return trial.SendRequest(commands=[command], speed=speed)


def apply(state, frame: bytes):
    """The two operations of the protocol, as the browser applies them."""
    for line in frame.decode().splitlines():
        if not line.startswith("data: {"):
            continue
        for op in json.loads(line[6:]).get("operations", ()):
            *path, last = op["path"] or [None]
            if last is None:
                state = json.loads(json.dumps(op["value"]))
                continue
            at = state
            for key in path:
                at = at[int(key)] if isinstance(at, list) else at[key]
            if isinstance(at, list):
                last = int(last)
                if last == len(at):
                    at.append(None)
            at[last] = at[last] + op["value"] if op["type"] == "append-text" else op["value"]
    return state


async def read(response, until=lambda state: False):
    state = None
    async for frame in response.body_iterator:
        state = apply(state, frame)
        if state and until(state):
            await response.body_iterator.aclose()  # the browser goes away
            break
    return state


@pytest.fixture(autouse=True)
def no_thread():
    trial.threads.clear()


def test_the_schedule_follows_the_recorded_times():
    events = trial.schedule(TRACE)
    assert [(at, kind) for at, kind, _ in events[:4]] == [
        (2, "call"), (2, "call"), (2.005, "result"), (5, "result")]  # fmt: skip
    assert events[4][0] == 20
    assert "".join(v for _, kind, v in events if kind == "text") == "Le phare montre.\n\nLa côte."


def test_a_run_streams_its_steps_then_its_answer():
    async def scenario():
        streamed = await read(await trial.send("t", request(1000), TRACE))
        assert (await trial.read_thread("t")) == {"running": False, "state": streamed}
        return streamed["messages"]

    asked, answer = asyncio.run(scenario())
    assert asked == message("Que montre le phare ?")
    assert answer["status"] == "complete"
    search, span, text = answer["parts"]
    assert (search["result"], span["result"]) == ({"passages": 2}, {"passages": 1})
    assert text["text"].endswith("La côte.")


def test_a_run_goes_on_without_a_reader_and_is_taken_up_whole():
    async def scenario():
        first = await trial.send("t", request(100), TRACE)
        partial = await read(first, lambda s: len(s["messages"]) == 2 and s["messages"][1]["parts"])
        assert "result" not in partial["messages"][1]["parts"][0]
        assert (await trial.read_thread("t"))["running"]
        with pytest.raises(HTTPException):  # one run at a time
            await trial.send("t", request(100), TRACE)
        return await read(await trial.resume("t")), (await trial.read_thread("t"))["state"]

    resumed, kept = asyncio.run(scenario())
    assert resumed == kept
    assert resumed["messages"][1]["status"] == "complete"


def test_stopping_ends_the_run_and_keeps_what_was_done():
    async def scenario():
        response = await trial.send("t", request(20), TRACE)
        reading = asyncio.create_task(read(response))
        await asyncio.sleep(0.17)  # 3.4 s of the inquiry: c1 is still open
        state = await trial.stop("t")
        assert await reading == state
        with pytest.raises(HTTPException):
            await trial.stop("t")
        return state["messages"]

    answer = asyncio.run(scenario())[1]
    assert answer["status"] == "stopped"
    assert [p["result"] for p in answer["parts"]] == [{"interrupted": True}, {"passages": 1}]


def test_a_remark_enters_the_thread_and_a_call_in_progress_keeps_its_place():
    async def scenario():
        response = await trial.send("t", request(20), TRACE)
        reading = asyncio.create_task(read(response))
        await asyncio.sleep(0.17)  # 3.4 s of the inquiry: c1 is still open
        await trial.remark("t", trial.UserMessage(**message("Et la mer ?", "u2")))
        return (await reading)["messages"]

    asked, before, remark, after = asyncio.run(scenario())
    assert remark["parts"][0]["text"] == "Et la mer ?"
    assert before["parts"][0]["result"] == {"passages": 2}
    assert [m["status"] for m in (before, after)] == ["complete", "complete"]
    assert after["parts"][0]["text"].startswith("Le phare")
