"""The replay of a session in the chat (src/api/chat_trial.py) and the reflection drawn from it
(src/api/reflection.py). An invented session, replayed fast. The routes are called as functions on
one event loop, since a run must outlive the request that started it."""

from __future__ import annotations

import asyncio
import json

import pytest
from fastapi import HTTPException

from src.api import chat_trial as trial
from src.api.reflection import Reflection


def use(second: float, id: str, tool: str, **given) -> dict:
    block = {"type": "tool_use", "id": id, "name": f"mcp__bergson__{tool}", "input": given}
    return event("assistant", second, block)


def result(second: float, id: str, answer: dict | None) -> dict:
    block = {
        "type": "tool_result",
        "tool_use_id": id,
        "content": json.dumps("refused" if answer is None else answer),
    }
    return event("user", second, {**block, "is_error": answer is None})


def event(role: str, second: float, block: dict) -> dict:
    stamp = f"2026-01-01T10:00:{second:06.3f}Z"
    return {"type": role, "timestamp": stamp, "message": {"content": [block]}}


def passage(id: str, *searches: str) -> dict:
    citation = f"Fable, Les Phares (1900), p. 3 [{id}]"
    ranks = {search: 1 for search in searches}
    return {"passage_id": id, "citation": citation, "text": "Secret.", "ranks": ranks}


SEA = {"id": "q1", "parent": "q0", "type": 2, "text": "Et la mer ?", "hypothesis": "Sombre."}
FOG = {"id": "q2", "parent": "q1", "kind": "counter_check", "text": "Et la brume ?",
       "hypothesis": "Rien."}  # fmt: skip
OPENING = {"question": "Que montre le phare ?", "types": [5, 2], "hypothesis": "La côte."}
SESSION = [
    {"type": "system", "subtype": "init"},
    use(0, "w1", "write_trace", **OPENING),
    result(0.5, "w1", {"trace_id": "t"}),
    use(1, "w2", "write_trace", trace_id="t", questions=[SEA]),
    result(1.5, "w2", {}),
    use(2, "s1", "search", queries=[
        {"query": "phare", "question_id": "q0"},
        {"query": "mer", "question_id": "q1", "work_ids": ["1896_MM"]}]),
    use(2, "r1", "read_span", passage_id="p1", question_id="q1"),
    result(2.1, "r1", passage("p1")),
    result(5, "s1", {"searches": [{"id": "c1", "found": 2}, {"id": "c2", "found": 1}],
                     "passages": [passage("p1", "c1", "c2"), passage("p2", "c1")]}),
    event("assistant", 6, {"type": "text", "text": "Les passages sont lus."}),
    use(7, "w3", "write_trace", trace_id="t", moves=[
        {"kind": "answers", "question": "q1", "note": "Refusé."}]),
    result(7.1, "w3", None),
    use(8, "w4", "write_trace", trace_id="t", questions=[FOG], moves=[
        {"kind": "astonishment", "question": "q1", "note": "La mer éclaire.",
         "verdicts": [{"question": "q1", "verdict": "open"}]},
        {"kind": "raises", "note": "Et sans lumière ?", "creates": "q2"},
        {"kind": "sets_aside", "note": "Hors sujet.", "passages": ["p2"]},
        {"kind": "answers", "question": "q1", "note": "Elle éclaire.",
         "verdicts": [{"question": "q1", "verdict": "refuted"}]}]),
    result(8.1, "w4", {}),
    use(9, "w6", "write_trace", trace_id="t", moves=[
        {"kind": "tension", "question": "q1", "note": "La brume gêne."}]),
    result(9.1, "w6", {}),
    use(20, "w5", "write_trace", trace_id="t",
        answer={"passages": ["p1"], "parts": [{"text": "Le phare montre."}, {"text": "La côte."}]}),
    result(20.1, "w5", {}),
    event("assistant", 25, {"type": "text", "text": "La réponse, dite une seconde fois."}),
]  # fmt: skip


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


def reflected(message: dict) -> dict:
    return message["parts"][0]["data"]


def questions(message: dict) -> dict[str, dict]:
    return {q["id"]: q for q in reflected(message)["questions"]}


@pytest.fixture(autouse=True)
def no_thread():
    trial.threads.clear()


def written(session: list[dict]) -> dict:
    messages = [{"parts": []}]
    reflection = Reflection(messages)
    for _, block in trial.schedule(session):
        reflection.read(block)
    return messages[0]


def test_the_types_come_first_then_each_question_with_its_calls():
    start = reflected(written(SESSION[:3]))
    assert start["types"] == [5, 2]
    assert [(q["id"], q["hypothesis"]) for q in start["questions"]] == [("q0", "La côte.")]

    shown = questions(written(SESSION))
    (query,) = shown["q0"]["steps"]
    assert (query["about"], query["outcome"]["count"]) == ("phare", 2)
    query, reading = shown["q1"]["steps"]
    assert query["works"] == ["Matière et mémoire"]
    assert query["outcome"]["named"] == ["Les Phares (1900), p. 3"]
    assert reading["about"] == "Les Phares (1900), p. 3"


def test_what_is_found_joins_its_question_and_a_refused_trace_is_not_shown():
    message = written(SESSION)
    sea, fog = questions(message)["q1"], questions(message)["q2"]
    assert sea["found"][:1] == [{"kind": "astonishment", "note": "La mer éclaire.", "late": False}]
    # Written after the sub-question it raised: told after it.
    assert sea["found"][1]["late"]
    assert (sea["conclusion"], sea["verdict"]) == ("Elle éclaire.", "refuted")
    assert (fog["born"], fog["counter"], fog["parent"]) == ("Et sans lumière ?", True, "q1")
    assert reflected(message)["aside"] == [{"note": "Hors sujet.", "passages": 1}]


def test_the_text_of_a_passage_is_never_sent():
    assert "Secret" not in json.dumps(written(SESSION))


def test_a_run_streams_the_reflection_then_the_answer():
    async def scenario():
        streamed = await read(await trial.send("t", request(1000), SESSION))
        assert (await trial.read_thread("t")) == {"running": False, "state": streamed}
        return streamed["messages"]

    asked, answer = asyncio.run(scenario())
    assert asked == message("Que montre le phare ?")
    assert answer["status"] == "complete"
    assert answer["parts"][0] == written(SESSION[:-1])["parts"][0]
    assert answer["parts"][1] == {"type": "text", "text": "Le phare montre.\n\nLa côte."}


def test_a_run_goes_on_without_a_reader_and_is_taken_up_whole():
    async def scenario():
        first = await trial.send("t", request(100), SESSION)
        partial = await read(first, lambda s: len(s["messages"]) == 2 and s["messages"][1]["parts"])
        assert len(questions(partial["messages"][1])) == 1
        assert (await trial.read_thread("t"))["running"]
        with pytest.raises(HTTPException):  # one run at a time
            await trial.send("t", request(100), SESSION)
        return await read(await trial.resume("t")), (await trial.read_thread("t"))["state"]

    resumed, kept = asyncio.run(scenario())
    assert resumed == kept
    assert resumed["messages"][1]["status"] == "complete"


def test_stopping_ends_the_run_and_keeps_what_was_done():
    async def scenario():
        response = await trial.send("t", request(20), SESSION)
        reading = asyncio.create_task(read(response))
        await asyncio.sleep(0.17)  # 3.4 s of the session: the search is still open
        state = await trial.stop("t")
        assert await reading == state
        with pytest.raises(HTTPException):
            await trial.stop("t")
        return state["messages"]

    answer = asyncio.run(scenario())[1]
    assert answer["status"] == "stopped"
    query, reading = questions(answer)["q1"]["steps"]
    assert query["outcome"] == {"interrupted": True}
    assert reading["outcome"]["count"] == 1


def test_after_a_remark_the_reflection_goes_on_under_it():
    async def scenario():
        response = await trial.send("t", request(20), SESSION)
        reading = asyncio.create_task(read(response))
        await asyncio.sleep(0.17)
        await trial.remark("t", trial.UserMessage(**message("Et la mer ?", "u2")))
        return (await reading)["messages"]

    asked, before, remark, after = asyncio.run(scenario())
    assert remark["parts"][0]["text"] == "Et la mer ?"
    # The search in progress ends where it began; what is found next is told under the remark.
    assert questions(before)["q1"]["steps"][0]["outcome"]["count"] == 1
    assert questions(before)["q1"]["conclusion"] is None
    sea = questions(after)["q1"]
    assert (sea["again"], sea["hypothesis"], sea["conclusion"]) == (True, None, "Elle éclaire.")
    assert [m["status"] for m in (before, after)] == ["complete", "complete"]
