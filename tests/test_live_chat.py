"""The chat answered by Claude Code (src/api/runs.py, agent.py, guard.py), with tests/fake_claude.py
in its place: real processes, no model, no cost."""

from __future__ import annotations

import asyncio
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
from fastapi import HTTPException

from src.api import chat, guard
from src.api.agent import SORTING, ClaudeCode
from src.api.runs import part
from tests.test_chat import (
    FOG,
    SEA,
    SESSION,
    engine,
    event,
    message,
    questions,
    read,
    result,
    saved,
    use,
)

__all__ = ["engine"]
FAKE = Path(__file__).with_name("fake_claude.py")
SLEEP = "import time; time.sleep(60)"
SAID = [event("assistant", 0, {"type": "text", "text": "Je veux dire que la mer luit."})]


@pytest.fixture()
def claude(tmp_path, monkeypatch):
    """Settings that run the fake, and what it was told."""
    server = socket.create_server(("127.0.0.1", 0))
    file, log = tmp_path / "play.json", tmp_path / "log"
    monkeypatch.setenv("FAKE_CLAUDE", str(file))

    class Set:
        mcp = server

        def play(self, first=SESSION, resumed=SAID, speed=40, minutes="1", **more) -> ClaudeCode:
            played = {"first": first, "resumed": resumed, "speed": speed, "log": str(log)}
            file.write_text(json.dumps(played | more), encoding="utf-8")
            url = f"http://127.0.0.1:{server.getsockname()[1]}/mcp"
            folder = str(tmp_path / "chat")
            return ClaudeCode(program=str(FAKE), mcp_url=url, folder=folder, minutes=minutes)

        def told(self) -> list:
            return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]

        def said(self) -> list[str]:
            told = [m for m in self.told() if isinstance(m, dict) and m["type"] == "user"]
            return [m["message"]["content"] for m in told]

    yield Set()
    server.close()


def request(text="Que montre le phare ?") -> chat.SendRequest:
    return chat.SendRequest(commands=[{"type": "add-message", "message": message(text)}])


async def opened(engine, settings) -> int:
    return (await chat.open_thread(request(), settings, engine))["conversation_id"]


async def finished(engine, thread) -> list[dict]:
    if thread in chat.runs:
        await asyncio.wait_for(chat.runs[thread].done.wait(), 15)
    return saved(engine, thread)


async def followed(thread, seen: list) -> None:
    """Keeps every state the page would show."""
    await read(await chat.resume(thread), lambda s: seen.append(json.loads(json.dumps(s))))


async def when(thread, engine, ready) -> None:
    for _ in range(500):
        kept = saved(engine, thread)
        if len(kept) > 1 and ready(kept):
            return
        await asyncio.sleep(0.02)
    raise AssertionError("never came")


def nothing_left(settings) -> bool:
    for _ in range(60):
        if not list(settings.home.glob("*.process.json")):
            return True
        time.sleep(0.1)
    return False


def test_an_inquiry_ends_with_the_answer_of_its_trace_and_is_drafted_on_the_way(engine, claude):
    settings, seen = claude.play(speed=20), []

    async def scenario():
        thread = await opened(engine, settings)
        await followed(thread, seen)
        return await finished(engine, thread)

    asked, answer = asyncio.run(scenario())
    about = part(answer, "run")
    assert (answer["status"], answer["trace_id"]) == ("complete", "t")
    assert [p.get("name", p["type"]) for p in answer["parts"]] == [
        "run", "reflection", "said", "text"]  # fmt: skip
    assert part(answer, "said")["text"] == "Les passages sont lus."
    assert answer["parts"][-1]["text"] == "Le phare montre.\n\nLa côte."
    assert (about["answered"], about["unfinished"], about["cost"]) == (True, False, 0.01)
    assert questions(answer)["q1"]["conclusion"]["note"] == "Elle éclaire."
    assert "draft" not in json.dumps(answer)
    # Stopped once the answer was accepted, not left to say it again
    assert claude.told()[-1]["type"] == "control_request"
    command = claude.told()[0]
    assert claude.said() == ["Que montre le phare ?"]
    # The agent opens dissect itself, when the sorting text says so
    assert command[command.index("--append-system-prompt") + 1] == SORTING.read_text()
    assert command[command.index("--tools") + 1] == "Skill"
    assert command[command.index("--session-id") + 1] == about["session"]
    shown = [s["messages"][1] for s in seen if len(s["messages"]) > 1]
    drafts = [q for m in shown if part(m, "reflection") for q in questions(m).values()]
    notes = {q["conclusion"]["note"] for q in drafts if (q["conclusion"] or {}).get("draft")}
    # The first was refused by the server: shown as a draft, then gone
    assert notes == {"Refusé.", "Elle éclaire."}
    texts = [m["parts"][-1]["text"] for m in shown if part(m, "run").get("draft")]
    assert texts and all("Le phare montre.\n\nLa côte.".startswith(t) for t in texts)
    assert nothing_left(settings)


def test_what_the_agent_says_before_a_search_stays_before_it(engine, claude):
    searching = [
        event("assistant", 0, {"type": "text", "text": "Je vérifie."}),
        *(e for e in SESSION if "s1" in json.dumps(e)),
        event("assistant", 6, {"type": "text", "text": "Passages: a, b\n\nLa mer luit."}),
    ]
    settings = claude.play(first=searching)

    async def scenario():
        return await finished(engine, await opened(engine, settings))

    answer = asyncio.run(scenario())[1]
    assert [p.get("name", p["type"]) for p in answer["parts"]] == [
        "run", "said", "reflection", "text"]  # fmt: skip
    assert part(answer, "said")["text"] == "Je vérifie."
    assert answer["parts"][-1]["text"] == "La mer luit."


def test_a_remark_waits_until_the_agent_reads_it(engine, claude):
    settings, seen = claude.play(speed=5), []

    async def scenario():
        thread = await opened(engine, settings)
        following = asyncio.create_task(followed(thread, seen))
        await when(thread, engine, lambda m: "q1" in json.dumps(m) and "mer" in json.dumps(m[1]))
        await chat.remark(thread, chat.UserMessage(**message("Et la mer ?", "u2")))
        await when(thread, engine, lambda m: "waiting" in part(m[1], "run"))
        kept = saved(engine, thread)
        messages = await finished(engine, thread)
        await following
        return kept, messages

    kept, (asked, before, remark, after) = asyncio.run(scenario())
    assert remark == message("Et la mer ?", "u2")
    assert claude.said()[1] == "Et la mer ?"
    waiting = [s for s in seen if part(s["messages"][-1], "run").get("waiting")]
    assert waiting and all(len(s["messages"]) == 2 for s in waiting)
    assert part(kept[1], "run")["waiting"] == [remark]  # what a killed server would leave
    assert "waiting" not in part(before, "run")
    assert (before["status"], after["status"]) == ("complete", "complete")
    assert questions(after)["q1"]["again"]


def test_a_remark_too_late_for_the_inquiry_is_answered_next(engine, claude):
    settings = claude.play(speed=2)

    async def scenario():
        thread = await opened(engine, settings)
        await when(thread, engine, lambda m: "La brume gêne" in str(m))
        await asyncio.sleep(1)
        remark = message("Quoi ?", "u2")
        chat.runs[thread].inbox.put_nowait(("remark", remark))
        return await finished(engine, thread)

    # The whole session but its last calls: the turn ends by a text
    claude.play(first=[*SESSION[:-3], event("assistant", 14, {"type": "text", "text": "Voilà."})],
                speed=2)  # fmt: skip
    asked, before, remark, after = asyncio.run(scenario())
    assert before["parts"][-1]["text"] == "Voilà."
    assert after["parts"][-1]["text"] == "Je veux dire que la mer luit."
    assert "answered" not in part(after, "run")


def test_stopping_ends_the_process_and_a_message_takes_the_inquiry_up_again(engine, claude):
    more = [
        use(0, "w8", "write_trace", trace_id="t", questions=[{**FOG, "id": "q9"}], moves=[
            {"kind": "answers", "question": "q1", "note": "Elle éclaire."}]),
        result(0.1, "w8", {}),
        *SESSION[-3:-1],
    ]  # fmt: skip
    settings = claude.play(speed=2, resumed=more)

    async def scenario():
        thread = await opened(engine, settings)
        await when(thread, engine, lambda m: "La mer" not in json.dumps(m) and "q1" in str(m))
        (process,) = settings.home.glob("*.process.json")
        pid = json.loads(process.read_text())["pid"]
        messages = (await chat.stop(thread, engine))["messages"]
        assert nothing_left(settings) and guard.started_at(pid) == ""
        claude.play(resumed=more)
        await read(await chat.send(thread, request("Oui, reprends."), settings, engine))
        return messages[1], saved(engine, thread)[3]

    stopped, taken_up = asyncio.run(scenario())
    about = part(stopped, "run")
    assert (stopped["status"], about["unfinished"], about["cost"]) == ("stopped", True, 0.01)
    assert "problem" not in about
    assert claude.said() == ["Que montre le phare ?", "Oui, reprends."]
    (resumed,) = (c for c in claude.told() if isinstance(c, list) and "--resume" in c)
    assert resumed[-1] == about["session"] == part(taken_up, "run")["session"]
    sea = questions(taken_up)["q1"]
    assert (sea["again"], sea["text"]) == (True, SEA["text"])
    assert (taken_up["status"], taken_up["trace_id"]) == ("complete", "t")
    assert taken_up["parts"][2]["text"] == "Le phare montre.\n\nLa côte."


def test_an_inquiry_left_aside_is_kept_so_and_the_agent_is_told(engine, claude):
    settings = claude.play(speed=2)

    async def scenario():
        thread = await opened(engine, settings)
        await when(thread, engine, lambda m: "q1" in json.dumps(m))
        await chat.stop(thread, engine)
        calls = len(claude.told())
        kept = chat.decline(thread, engine)["messages"]
        assert part(kept[1], "run")["declined"] and kept == saved(engine, thread)
        assert len(claude.told()) == calls  # the agent was not called for it
        await read(await chat.send(thread, request("Que veux-tu dire ?"), settings, engine))
        with pytest.raises(HTTPException):
            chat.decline(thread, engine)
        return saved(engine, thread)[3]

    reply = asyncio.run(scenario())
    assert claude.said()[1].startswith("[Note de l’application")
    assert claude.said()[1].endswith("Que veux-tu dire ?")
    # A plain reply: no reflection, nothing said to come from the trace
    assert [p["type"] for p in reply["parts"]] == ["data", "text"]
    assert reply["parts"][1]["text"] == "Je veux dire que la mer luit."
    assert "answered" not in part(reply, "run")


@pytest.mark.parametrize(
    ("more", "problem"),
    [
        ({"servers": "failed"}, "mcp_down"),
        ({"result": {"subtype": "error_max_budget_usd", "is_error": True}}, "budget"),
        ({"minutes": "0.01"}, "time"),
        ({"first": [{**SAID[0], "error": "authentication_failed"}]}, "signed_out"),
        ({"result": {"is_error": True, "result": "Panne."}}, "failed"),
    ],
)
def test_what_goes_wrong_is_named(engine, claude, more, problem):
    settings = claude.play(**{"first": SESSION[:5], "speed": 2, **more})

    async def scenario():
        return await finished(engine, await opened(engine, settings))

    answer = asyncio.run(scenario())[1]
    assert (answer["status"], part(answer, "run")["problem"]) == ("failed", problem)
    # Nothing to take up again when the model was never reached
    assert ("session" in part(answer, "run")) == (problem not in ("mcp_down", "signed_out"))
    assert nothing_left(settings)


def test_the_server_of_the_texts_going_down_ends_the_inquiry(engine, claude):
    settings = claude.play(speed=2)

    async def scenario():
        thread = await opened(engine, settings)
        await when(thread, engine, lambda m: "q1" in json.dumps(m))
        claude.mcp.close()
        return await finished(engine, thread)

    # The refused write of the session is the first error the agent gets
    answer = asyncio.run(scenario())[1]
    assert part(answer, "run")["problem"] == "mcp_down"
    assert settings.problem() == "mcp_down"


def test_one_inquiry_at_a_time(engine, claude):
    settings = claude.play(speed=2)

    async def scenario():
        thread = await opened(engine, settings)
        with pytest.raises(HTTPException) as refused:
            await opened(engine, settings)
        assert refused.value.detail == "busy"
        await chat.stop(thread, engine)

    asyncio.run(scenario())


def launch(folder: Path, *command: str) -> tuple[subprocess.Popen, int, dict]:
    """A guard and its command, as the API starts them."""
    read_end, lifeline = os.pipe()
    record = folder / "a.process.json"
    guarded = subprocess.Popen(
        guard.command(read_end, record, *command),
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, **guard.launch_options(read_end),
    )  # fmt: skip
    os.close(read_end)
    while not record.exists() or not record.read_text():
        time.sleep(0.02)
    return guarded, lifeline, json.loads(record.read_text())


def test_the_command_ends_with_the_api_even_when_it_refuses_to(tmp_path):
    deaf = "import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)"
    guarded, lifeline, names = launch(tmp_path, sys.executable, "-c", deaf)
    time.sleep(0.5)
    assert guard.sweep(tmp_path) == []  # it has its guard: another API may be using it
    os.close(lifeline)  # what the system does when the API is killed
    guarded.wait(10)
    assert guard.started_at(names["pid"]) == ""
    assert not list(tmp_path.iterdir())


def ended(pid: int) -> bool:
    for _ in range(100):
        if not guard.started_at(pid):
            return True
        time.sleep(0.05)
    return False


def test_what_a_killed_guard_left_is_ended(tmp_path):
    """By Windows itself; elsewhere by the next API."""
    guarded, lifeline, names = launch(tmp_path, sys.executable, "-c", SLEEP)
    guarded.kill()
    guarded.wait()
    if guard.WINDOWS:
        assert ended(names["pid"])
        assert guard.sweep(tmp_path) == []
    else:
        assert guard.started_at(names["pid"])
        assert guard.sweep(tmp_path) == [names["pid"]]
        assert ended(names["pid"])
    assert not list(tmp_path.glob("*.process.json"))
    os.close(lifeline)


@pytest.mark.parametrize("by_force", [False, True])
def test_the_command_and_what_it_started_end_when_the_api_is_killed(tmp_path, by_force):
    """The API here is a process of its own, ended without a word: nothing but the pipe tells."""
    child = tmp_path / "child"
    parent = (
        "import subprocess, sys, pathlib, time; "
        f"p = subprocess.Popen([sys.executable, '-c', {SLEEP!r}]); "
        "pathlib.Path(sys.argv[1]).write_text(str(p.pid)); time.sleep(60)"
    )
    api = tmp_path / "api.py"
    api.write_text(
        "import os, pathlib, subprocess, sys, time\n"
        f"sys.path.insert(0, {str(Path(guard.__file__).parents[2])!r})\n"
        "from src.api import guard\n"
        "read_end, lifeline = os.pipe()\n"
        "command = guard.command(read_end, pathlib.Path(sys.argv[1]), sys.executable, '-c',"
        " sys.argv[2], sys.argv[3])\n"
        "subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,"
        " **guard.launch_options(read_end))\n"
        "os.close(read_end)\n"
        "time.sleep(60)\n",
        encoding="utf-8",
    )
    record = tmp_path / "a.process.json"
    running = subprocess.Popen([sys.executable, str(api), str(record), parent, str(child)])
    for _ in range(200):
        if child.exists() and child.read_text() and record.exists() and record.read_text():
            break
        time.sleep(0.05)
    names, grandchild = json.loads(record.read_text()), int(child.read_text())
    assert guard.started_at(names["pid"]) and guard.started_at(grandchild)
    guard.end(running.pid, by_force=by_force)
    running.wait(10)
    assert ended(names["pid"]) and ended(grandchild) and ended(names["guard"])
