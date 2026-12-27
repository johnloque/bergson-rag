"""The chat (src/api/chat.py), its threads kept in a temporary base, and the reflection drawn from a
session (src/api/reflection.py). An invented session, replayed fast. The routes are called as
functions on one event loop, since a run must outlive the request that started it."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlmodel import Session, SQLModel, create_engine, select

from src.api import chat, main, persistence
from src.api.models import ChatMessageRow, Conversation
from src.api.reflection import Reflection, drafted
from src.api.runs import part, patch, schedule, write_text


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
    citation = f"Fable, Les Phares (1900), p. 3-4 [{id}]"
    ranks = {search: 1 for search in searches}
    return {"passage_id": id, "citation": citation, "text": "Secret.", "ranks": ranks}


P1, P2, P3 = "fable_1900_PHA_s1_p1", "fable_1900_PHA_s1_p2", "fable_1910_NAV_s1_p2"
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
    use(2, "r1", "read_span", passage_id=P1, question_id="q1"),
    result(2.1, "r1", passage(P1)),
    result(5, "s1", {"searches": [{"id": "c1", "found": 2}, {"id": "c2", "found": 1}],
                     "passages": [passage(P1, "c1", "c2"), passage(P2, "c1")]}),
    event("assistant", 6, {"type": "text", "text": "Les passages sont lus."}),
    use(7, "w3", "write_trace", trace_id="t", moves=[
        {"kind": "answers", "question": "q1", "note": "Refusé."}]),
    result(7.1, "w3", None),
    use(8, "w4", "write_trace", trace_id="t", questions=[FOG], moves=[
        {"kind": "astonishment", "question": "q1", "note": "La mer éclaire (s1_p1).",
         "rests_on": ["r1", {"passage": P1, "quote": "la mer"}],
         "verdicts": [{"question": "q1", "verdict": "open",
                       "rests_on": [{"passage": P2, "quote": "luit"}]}]},
        {"kind": "raises", "note": "Et sans lumière ?", "creates": "q2"},
        {"kind": "sets_aside", "note": "Hors sujet.", "passages": [P2]},
        {"kind": "answers", "question": "q1", "note": "Elle éclaire.",
         "verdicts": [{"question": "q1", "verdict": "refuted"}]}]),
    result(8.1, "w4", {}),
    use(9, "w6", "write_trace", trace_id="t", moves=[
        {"kind": "tension", "question": "q1", "note": "La brume gêne."}]),
    result(9.1, "w6", {}),
    use(20, "w5", "write_trace", trace_id="t",
        answer={"passages": [P1], "parts": [{"text": "Le phare montre."}, {"text": "La côte."}]}),
    result(20.1, "w5", {}),
    event("assistant", 25, {"type": "text", "text": "La réponse, dite une seconde fois."}),
]  # fmt: skip


def message(text: str, id: str = "u1") -> dict:
    return {"id": id, "role": "user", "parts": [{"type": "text", "text": text}]}


def request(speed: float) -> chat.SendRequest:
    command = {"type": "add-message", "message": message("Que montre le phare ?")}
    return chat.SendRequest(commands=[command], speed=speed)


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
    return part(message, "reflection")


def questions(message: dict) -> dict[str, dict]:
    return {q["id"]: q for q in reflected(message)["questions"]}


@pytest.fixture()
def engine(tmp_path):
    made = create_engine(
        f"sqlite:///{tmp_path / 'app.db'}", connect_args={"check_same_thread": False}
    )
    SQLModel.metadata.create_all(made)
    yield made
    chat.runs.clear()


def saved(engine, thread: int) -> list[dict]:
    with Session(engine) as session:
        return persistence.get_chat_messages(session, thread)


async def opened(engine, speed: float) -> int:
    return (await chat.open_thread(request(speed), SESSION, engine))["conversation_id"]


def written(session: list[dict]) -> dict:
    messages = [{"parts": []}]
    reflection = Reflection(messages)
    for _, block in schedule(session):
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
    assert query["outcome"]["named"] == reading["outcome"]["named"] == [P1]


def test_opening_the_method_is_not_shown_as_a_search():
    opens = {"type": "tool_use", "id": "k", "name": "Skill", "input": {"skill": "dissect"}}
    launched = {"type": "tool_result", "tool_use_id": "k", "content": "Launching skill: dissect"}
    opening = [event("assistant", 0, opens), event("user", 0.1, launched)]
    assert written(opening) == {"parts": []}
    assert written([*opening, *SESSION[1:]]) == written(SESSION)


def test_what_is_found_joins_its_question_and_a_refused_trace_is_not_shown():
    message = written(SESSION)
    sea, fog = questions(message)["q1"], questions(message)["q2"]
    note = {"note": "La mer éclaire (s1_p1).", "on": [P1, P2]}
    assert sea["found"][:1] == [{"kind": "astonishment", **note, "late": False}]
    # Written after the sub-question it raised: told after it.
    assert sea["found"][1]["late"]
    assert sea["conclusion"] == {"note": "Elle éclaire.", "on": []}
    assert sea["verdict"] == "refuted"
    assert fog["start"] == {"note": "Et sans lumière ?", "points": []}
    assert sea["start"] is None
    assert (fog["counter"], fog["parent"]) == (True, "q1")
    assert reflected(message)["aside"] == [{"note": "Hors sujet.", "on": [P2]}]


def test_a_question_tells_what_it_starts_from_once_the_server_took_it():
    uses = {"call_id": "c3", "occurrences": 12, "works": [{"work_id": "1896_MM", "occurrences": 9}],
            "absent_from": ["1900_R"]}  # fmt: skip
    port = {"id": "q4", "parent": "q0", "type": 2, "text": "Et le port ?"}
    crew = {**port, "id": "q5", "text": "Et l'équipage ?"}
    report = {"id": "m1", "kind": "astonishment", "question": "q0", "note": "Il tourne.",
              "rests_on": [{"passage": P1, "quote": "la mer"}]}  # fmt: skip
    session = [
        *SESSION[:3],
        use(1, "l1", "uses_by_work", term="phare", question_id="q0"),
        result(2, "l1", uses),
        use(3, "w2", "write_trace", trace_id="t", questions=[port, crew], moves=[
            report,
            {"id": "m2", "kind": "raises", "creates": "q4", "note": "Aucun phare en 1900.",
             "rests_on": [{"call": "c3", "work": "1900_R"}]},
            {"id": "m3", "kind": "raises", "creates": "q5", "note": "Seul ?", "rests_on": ["m1"]}]),
        result(4, "w2", {}),
    ]  # fmt: skip
    shown = questions(written(session))
    assert shown["q4"]["start"] == {"note": "Aucun phare en 1900.", "points": [
        {"kind": "result", "call": "c3", "work": "1900_R", "tool": "uses_by_work",
         "terms": ["phare"], "total": 12, "count": 0}]}  # fmt: skip
    assert shown["q5"]["start"]["points"] == [
        {"kind": "conclusion", "move": "m1", "of": "astonishment", "note": "Il tourne.",
         "on": [P1], "question": "q0"}]  # fmt: skip


def test_each_passage_met_has_its_reference_even_when_only_pointed_to():
    pointing = {"groups": [{"words": [], "central": [{"passage_id": P3, "extract": "Secret."}]}]}
    session = [
        *SESSION,
        use(26, "l1", "lexical_field", terms=["phare"]),
        result(27, "l1", pointing),
    ]
    met = reflected(written(session))["passages"]
    assert {passage: ref["pages"] for passage, ref in met.items()} == {
        P1: "3-4",
        P2: "3-4",
        P3: None,
    }
    assert met[P1]["work_id"] == "1900_PHA"
    assert "Secret" not in json.dumps(written(session))  # never the text


def test_a_run_streams_the_reflection_then_the_answer_and_is_kept(engine):
    async def scenario():
        thread = await opened(engine, 1000)
        await chat.runs[thread].done.wait()
        state = await read(await chat.send(thread, request(1000), SESSION, engine))
        read_again = await chat.read_thread(thread, engine)
        assert read_again == {"running": False, "state": state}
        return thread, state["messages"]

    thread, messages = asyncio.run(scenario())
    assert [m["role"] for m in messages] == ["user", "assistant"] * 2
    asked, answer = messages[2:]
    assert asked == message("Que montre le phare ?")
    assert (answer["status"], answer["trace_id"]) == ("complete", "t")
    assert part(answer, "run") == {"engine": "replay", "answered": True}
    assert answer["parts"][1] == written(SESSION[:-1])["parts"][0]
    # What the agent said on the way stays, before the answer
    said = {"type": "data", "name": "said", "data": {"text": "Les passages sont lus."}}
    assert answer["parts"][2] == said
    assert answer["parts"][3] == {"type": "text", "text": "Le phare montre.\n\nLa côte."}
    assert saved(engine, thread) == messages


def test_a_run_goes_on_without_a_reader_and_is_taken_up_whole(engine):
    async def scenario():
        thread = await opened(engine, 100)
        first = await chat.resume(thread)
        partial = await read(
            first, lambda s: len(s["messages"]) == 2 and s["messages"][1]["parts"][1:]
        )
        assert len(questions(partial["messages"][1])) == 1
        assert (await chat.read_thread(thread, engine))["running"]
        assert questions(saved(engine, thread)[1])  # saved on the way
        with pytest.raises(HTTPException):  # one run at a time
            await chat.send(thread, request(100), SESSION, engine)
        resumed = await read(await chat.resume(thread))
        return resumed, (await chat.read_thread(thread, engine))["state"]

    resumed, kept = asyncio.run(scenario())
    assert resumed == kept
    assert resumed["messages"][1]["status"] == "complete"


def test_stopping_ends_the_run_and_keeps_what_was_done(engine):
    async def scenario():
        thread = await opened(engine, 20)
        reading = asyncio.create_task(read(await chat.resume(thread)))
        await asyncio.sleep(0.17)  # 3.4 s of the session: the search is still open
        state = await chat.stop(thread, engine)
        assert await reading == state
        with pytest.raises(HTTPException):
            await chat.stop(thread, engine)
        assert saved(engine, thread) == state["messages"]
        return state["messages"]

    answer = asyncio.run(scenario())[1]
    assert answer["status"] == "stopped"
    query, reading = questions(answer)["q1"]["steps"]
    assert query["outcome"] == {"interrupted": True}
    assert reading["outcome"]["count"] == 1


def test_after_a_remark_the_reflection_goes_on_under_it(engine):
    async def scenario():
        thread = await opened(engine, 20)
        reading = asyncio.create_task(read(await chat.resume(thread)))
        await asyncio.sleep(0.17)
        await chat.remark(thread, chat.UserMessage(**message("Et la mer ?", "u2")))
        messages = (await reading)["messages"]
        assert saved(engine, thread) == messages
        return messages

    asked, before, remark, after = asyncio.run(scenario())
    assert remark["parts"][0]["text"] == "Et la mer ?"
    # The search in progress ends where it began; what is found next is told under the remark.
    assert questions(before)["q1"]["steps"][0]["outcome"]["count"] == 1
    assert questions(before)["q1"]["conclusion"] is None
    sea = questions(after)["q1"]
    assert (sea["again"], sea["hypothesis"]) == (True, None)
    assert sea["conclusion"]["note"] == "Elle éclaire."
    assert [(m["status"], m["trace_id"]) for m in (before, after)] == [("complete", "t")] * 2
    # Both messages can name what each of them tells
    assert P2 in reflected(before)["passages"] and P2 in reflected(after)["passages"]


def test_a_restart_ends_the_inquiry_and_a_new_message_starts_it_again(engine):
    async def before_restart():
        thread = await opened(engine, 20)
        await asyncio.sleep(0.17)
        with Session(engine) as session:  # what the base holds when the process is killed
            return thread, session.exec(select(ChatMessageRow)).all()

    async def after_restart(thread):
        first = await chat.read_thread(thread, engine)
        assert (await chat.read_thread(thread, engine)) == first
        await read(await chat.send(thread, request(1000), SESSION, engine))
        return first, saved(engine, thread)

    thread, rows = asyncio.run(before_restart())
    assert saved(engine, thread)[1]["status"] == "interrupted"  # stopped in good order
    with Session(engine) as session:
        for row in rows:
            session.merge(ChatMessageRow(**row.model_dump()))
        session.commit()
    assert saved(engine, thread)[1]["status"] == "running"

    first, messages = asyncio.run(after_restart(thread))
    cut = first["state"]["messages"][1]
    assert (first["running"], cut["status"]) == (False, "interrupted")
    assert questions(cut)["q1"]["steps"][0]["outcome"] == {"interrupted": True}
    assert [m.get("status") for m in messages] == [None, "interrupted", None, "complete"]
    assert questions(messages[3])["q0"]["again"] is False


def test_a_passage_is_read_from_a_thread_without_a_trace(engine):
    text = "Le phare éclaire la mer, non le port."
    point = SimpleNamespace(payload={"paragraph_ids": [P1], "text": text})
    index = SimpleNamespace(scroll=lambda *_, **__: ([point], None))
    said = f"Il dit : « éclaire la mer » [{P1}]. Le « port » reste noir."
    answer = {"id": "a1", "role": "assistant", "status": "complete", "trace_id": None,
              "parts": [{"type": "text", "text": said}]}  # fmt: skip
    with Session(engine) as session:
        thread = Conversation()
        session.add(thread)
        session.commit()
        number = thread.id
        persistence.save_chat_messages(session, number, [message("Où ?"), answer])
    read = chat.read_passage(number, P1, engine, index)
    assert [read.text[m.start : m.end] for m in read.marks] == ["éclaire la mer"]
    with pytest.raises(HTTPException) as missing:
        chat.read_passage(number, P2, engine, index)
    assert missing.value.status_code == 404


def test_the_technical_line_of_an_answer_is_not_shown():
    for text, shown in [
        (f"Passages: {P1}, {P2}\n\nC'est lui.", "C'est lui."),
        ("**Passages :** x\nOui.", "Oui."),
        ("Passages lus : deux.", "Passages lus : deux."),
    ]:
        answer = {"parts": []}
        write_text(answer, text)
        assert answer["parts"] == [{"type": "text", "text": shown}]
    for start in ("Pass", f"Passages: {P1[:9]}"):
        answer = {"parts": []}
        write_text(answer, start)
        assert answer["parts"] == []


def test_a_conversation_without_a_message_is_neither_listed_nor_opened(engine):
    """What the former search left in the base."""

    async def scenario():
        with Session(engine) as session:
            search = Conversation()
            session.add(search)
            session.commit()
            number = search.id
        thread = await opened(engine, 1000)
        await chat.runs[thread].done.wait()
        for missing in (number, 99):
            with pytest.raises(HTTPException) as refused:
                await chat.read_thread(missing, engine)
            assert refused.value.status_code == 404
        with pytest.raises(HTTPException):
            await chat.send(number, request(1000), SESSION, engine)
        return thread

    thread = asyncio.run(scenario())
    with Session(engine) as session:
        [listed] = main.list_conversations(session).conversations
        assert (listed.conversation_id, listed.first_query) == (thread, "Que montre le phare ?")
        renamed = main.rename_conversation(
            thread, main.RenameConversationRequest(title="Le phare"), session
        )
        assert (renamed.title, renamed.first_query) == ("Le phare", "Que montre le phare ?")


def test_deleting_a_thread_ends_its_run_and_deletes_its_messages(engine):
    async def scenario():
        thread = await opened(engine, 20)
        await asyncio.sleep(0.05)
        await chat.end_run(thread)
        with Session(engine) as session:
            main.delete_conversation(thread, session)
        await asyncio.sleep(0.05)
        assert thread not in chat.runs

    asyncio.run(scenario())
    with Session(engine) as session:
        assert not session.exec(select(ChatMessageRow)).all()
        assert not session.exec(select(Conversation)).all()


def test_what_answers_is_named_and_never_changed_for_another(monkeypatch, tmp_path):
    monkeypatch.delenv(chat.ENGINE_VARIABLE, raising=False)
    monkeypatch.delenv(chat.SESSION_VARIABLE, raising=False)
    assert chat.read_chat() == {"engine": None, "model": None, "problem": "no_engine"}
    with pytest.raises(HTTPException) as refused:
        chat.get_answerer()
    assert (refused.value.status_code, refused.value.detail) == (503, "no_engine")
    monkeypatch.setenv(chat.ENGINE_VARIABLE, "replay")
    assert chat.read_chat()["problem"] == "no_session"
    session = tmp_path / "session.json"
    session.write_text(json.dumps({"transcript": SESSION}))
    monkeypatch.setenv(chat.SESSION_VARIABLE, str(session))
    assert chat.read_chat() == {"engine": "replay", "model": None, "problem": None}
    assert chat.get_answerer() == SESSION
    # A session at hand does not stand in for an agent that cannot start
    monkeypatch.setenv(chat.ENGINE_VARIABLE, "claude")
    monkeypatch.setenv("BERGSON_CLAUDE", str(tmp_path / "absent"))
    assert chat.read_chat()["problem"] == "claude_missing"


def test_the_state_goes_from_one_to_the_next_by_its_smallest_changes():
    old = {"a": [1, {"t": "La mer"}], "b": {"x": 1}, "c": [1, 2]}
    new = {"a": [1, {"t": "La mer luit", "n": None}, 3], "b": {"y": 2}, "c": []}
    at = json.loads(json.dumps(old))
    patch(at, old, new)
    assert at == new


def test_a_draft_holds_only_whole_questions_and_moves():
    whole = json.dumps({"trace_id": "t", "moves": [
        {"kind": "answers", "question": "q1", "note": "Elle éclaire."},
        {"kind": "answers", "question": "q0", "note": "Le phare montre."}],
        "questions": [SEA]})  # fmt: skip
    seen = [drafted(whole[:end]) for end in range(len(whole) + 1)]
    counts = [len(d.get("moves", ())) for d in seen]
    assert counts == sorted(counts) and set(counts) == {0, 1, 2}
    assert all(m["note"].endswith(".") for d in seen for m in d.get("moves", ()))
    assert seen[-1] == json.loads(whole)
    answer = json.dumps({"answer": {"passages": [P1], "parts": [{"text": "Le phare"}]}})
    assert drafted(answer[:-8])["answer"]["parts"] == [{"text": "Le ph"}]
