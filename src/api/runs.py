"""One run of the chat: the answer to one message, written into the state of the thread as it comes.
Played from a recorded session (`Replay`), or by the user's Claude Code (`Live`).

A message of the agent starts with a part `run`, which says what answers and how it ended, then the
reflection, then the text. What is not certain yet, a `write_trace` the server has not accepted or
a text being written, is shown and not saved.
"""

from __future__ import annotations

import asyncio
import copy
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import uuid4

from assistant_stream import RunController

from src.api.agent import Agent, ClaudeCode
from src.api.reflection import Reflection, blocks, drafted, tool_answer

WORDS_PER_SECOND = 40
# While a text is written, which changes it at each word.
SAVE_EVERY_SECONDS = 1
SHOW_EVERY_SECONDS = 0.15
# Left to the agent to end its turn once interrupted, and tell what it spent.
GRACE_SECONDS = 4
# The first line dissect asks of an answer, for the evaluation: not for the reader.
PASSAGES_LINE = re.compile(r"\A\s*\**Passages\s*:[^\n]*\n*")
DECLINED = (
    "[Note de l’application : l’utilisateur a choisi de ne pas reprendre l’enquête interrompue. "
    "Son message :]\n\n"
)
# The error of an assistant message, when Claude Code could not reach the model.
ERRORS = {
    "authentication_failed": "signed_out",
    "oauth_org_not_allowed": "signed_out",
    "account_on_hold": "signed_out",
    "billing_error": "quota",
    "rate_limit": "quota",
    "overloaded": "overloaded",
}

log = logging.getLogger(__name__)


@dataclass
class Run:
    engine: str
    stream_id: str = field(default_factory=lambda: uuid4().hex)
    stopped: bool = False
    # Nothing sent from here on would reach the agent.
    closed: bool = False
    # What happens to the run, in order: ("remark", message), ("stop", None), ("event", event)...
    inbox: asyncio.Queue[tuple[str, Any]] = field(default_factory=asyncio.Queue)
    done: asyncio.Event = field(default_factory=asyncio.Event)

    def stop(self) -> None:
        self.stopped = self.closed = True
        self.inbox.put_nowait(("stop", None))


def patch(at: Any, old: Any, new: Any) -> None:
    """Brings the state of the stream from `old` to `new` by its smallest changes. `at` is the
    proxy of the container that holds `old`."""
    known = len(old) if isinstance(old, list) else old.keys()
    for key in range(len(new)) if isinstance(new, list) else new:
        if key >= known if isinstance(old, list) else key not in known:
            if isinstance(old, list):
                at.append(copy.deepcopy(new[key]))
            else:
                at[key] = copy.deepcopy(new[key])
            continue
        was, is_ = old[key], new[key]
        if was == is_:
            continue
        if isinstance(was, str) and isinstance(is_, str) and was and is_.startswith(was):
            at[key] += is_[len(was) :]
        elif (isinstance(was, list) and isinstance(is_, list) and len(was) <= len(is_)) or (
            isinstance(was, dict) and isinstance(is_, dict) and was.keys() <= is_.keys()
        ):
            patch(at[key], was, is_)
        else:
            at[key] = copy.deepcopy(is_)


def part(message: dict, name: str) -> dict | None:
    """The data of a part of a message, by its name."""
    return next((p["data"] for p in message["parts"] if p.get("name") == name), None)


def write_text(message: dict, text: str) -> None:
    text = PASSAGES_LINE.sub("", text)
    if "Passages:".startswith(text.strip()):  # nothing yet, or the start of that line
        return
    for known in message["parts"]:
        if known["type"] == "text":
            known["text"] = text
            return
    message["parts"].append({"type": "text", "text": text})


class Recorder:
    """The thread while a run writes it: `messages` holds what is certain, `publish` shows it and
    `save` keeps it, from the first message of the run on."""

    def __init__(
        self,
        controller: RunController,
        run: Run,
        thread: list[dict],
        save: Callable[[list[dict], int], None],
    ) -> None:
        self.controller, self.run, self.messages, self._save = controller, run, thread, save
        self.first, self.saved_at = len(thread), 0.0
        self.reflection = Reflection(self.messages)
        self.problem: str | None = None
        # The whole state first: a page that knows nothing can start from these bytes.
        self.shown = copy.deepcopy(thread)
        self.controller.state = {"messages": copy.deepcopy(thread)}

    @property
    def last(self) -> dict:
        return self.messages[-1]

    @property
    def about(self) -> dict:
        return part(self.last, "run")

    def describe(self) -> dict:
        return {"engine": self.run.engine}

    def open_message(self) -> None:
        self.messages.append(
            {
                "id": uuid4().hex,
                "role": "assistant",
                "status": "running",
                "parts": [{"type": "data", "name": "run", "data": self.describe()}],
                "trace_id": self.reflection.trace_id,
            }
        )

    def ahead(self) -> list[dict]:
        """The messages with what is not certain yet."""
        return copy.deepcopy(self.messages)

    def publish(self) -> None:
        new = self.ahead()
        patch(self.controller.state["messages"], self.shown, new)
        self.shown = new

    def save(self) -> None:
        self.publish()
        self._save(copy.deepcopy(self.messages[self.first :]), self.first)
        self.saved_at = asyncio.get_running_loop().time()

    def read(self, block: dict) -> None:
        self.reflection.read(block)
        self.last["trace_id"] = self.reflection.trace_id

    def take_remark(self, remark: dict) -> None:
        """A remark closes the current message, and the inquiry goes on under it."""
        self.last["status"] = "complete"
        self.messages.append(remark)
        self.open_message()
        self.save()

    async def play(self) -> None:
        raise NotImplementedError

    async def record(self) -> None:
        self.open_message()
        self.save()
        status = "failed"
        try:
            await self.play()
            status = "failed" if self.problem else "complete"
            if self.run.stopped:
                status = "stopped"
        except asyncio.CancelledError:  # the server is stopping
            status = "interrupted"
            raise
        except Exception:
            # The stream would end on a state still running
            log.exception("a run of the chat failed")
            self.problem = "failed"
        finally:
            self.run.closed = True
            self.reflection.interrupt()
            self.last["status"] = status
            self.finish()
            self.save()

    def finish(self) -> None:
        if self.problem:
            self.about["problem"] = self.problem


def schedule(transcript: list[dict]) -> list[tuple[float, dict]]:
    """The blocks of a session, each with its time in seconds from the first."""
    timed = [
        (datetime.fromisoformat(event["timestamp"]), block)
        for event in transcript
        for block in blocks(event)
    ]
    return [((at - timed[0][0]).total_seconds(), block) for at, block in timed]


class Replay(Recorder):
    """A recorded session at its own pace: no model, no cost. It answers any message alike."""

    def __init__(self, *args: Any, transcript: list[dict], speed: float) -> None:
        super().__init__(*args)
        self.events, self.speed = schedule(transcript), speed

    async def until(self, instant: float) -> bool:
        """Waits, taking remarks on the way. False when the run is stopped."""
        clock = asyncio.get_running_loop()
        while True:
            left = instant - clock.time()
            if left <= 0 and self.run.inbox.empty():
                return True
            try:
                kind, remark = await asyncio.wait_for(self.run.inbox.get(), max(left, 0.001))
            except TimeoutError:
                return True
            if kind == "stop":
                return False
            self.take_remark(remark)

    async def play(self) -> None:
        clock = asyncio.get_running_loop()
        start = clock.time()
        for at, block in self.events:
            if not await self.until(start + at / self.speed):
                return
            self.read(block)
            self.save()
            if self.reflection.answer is not None:
                break
        # The session gives the answer in one piece: its pace is made up.
        words = re.findall(r"\S+\s*", self.reflection.answer or "")
        self.about["answered"] = True
        start, said = clock.time(), ""
        for n, word in enumerate(words):
            if not await self.until(start + n / WORDS_PER_SECOND / self.speed):
                return
            said += word
            write_text(self.last, said)
            if clock.time() - self.saved_at >= SAVE_EVERY_SECONDS:
                self.save()
            else:
                self.publish()


class Live(Recorder):
    """The user's Claude Code. The agent finds the inquiry in its session, when it has one."""

    def __init__(self, *args: Any, settings: ClaudeCode) -> None:
        super().__init__(*args)
        self.settings = settings
        self.started = asyncio.get_running_loop().time()
        before = [m for m in self.messages if m["role"] == "assistant"]
        runs = [kept for m in before if (kept := part(m, "run")) and kept.get("session")]
        self.session = runs[-1]["session"] if runs else None
        self.resumed = self.session is not None
        # Claude Code counts what a session spent since its start
        self.spent = next((r["total"] for r in reversed(runs) if r.get("total")), 0.0)
        self.declined = bool(runs and runs[-1].get("declined"))
        self.unfinished = runs[-1]["unfinished"] if runs else True
        if self.resumed:
            self.reflection.remember([m for m in before if part(m, "run") in runs])
        else:
            self.session = str(uuid4())
        self.agent = Agent(settings, self.session)
        self.reached = self.resumed  # the model has answered in this session
        self.waiting: dict[str, dict] = {}  # remarks sent, not read yet
        self.ending = False
        self.written: dict[str, dict] = {}  # calls of write_trace not answered yet
        self.writing: tuple[str, str] | None = None  # the one being written, and its input so far
        self.speaking = ""  # the text being written
        self.said = ""  # the texts since the last call: the answer, if the turn ends there
        self.published_at = 0.0
        self.told_result = False

    def describe(self) -> dict:
        about = {
            "engine": "claude",
            "model": self.settings.model,
            "unfinished": self.unfinished,
        }
        # Kept only once there is something to take up again
        return about | ({"session": self.session} if self.reached else {})

    def ahead(self) -> list[dict]:
        messages, answer = copy.deepcopy(self.messages), None
        calls = list(self.written.values())
        if self.writing:
            calls.append(drafted(self.writing[1]))
        if calls and calls[-1] and not self.ending:
            try:
                messages, answer = self.reflection.with_draft(calls[-1])
            except (KeyError, TypeError, AttributeError, ValueError):
                pass  # not checked by the server yet: it may be anything
        last = messages[-1]
        if answer:
            write_text(last, answer)
            part(last, "run")["draft"] = True
        elif self.said + self.speaking and not self.reflection.telling:
            write_text(last, self.said + self.speaking)
        return messages

    def wait(self) -> None:
        """Tells the remarks not read yet, kept so should the server be killed."""
        self.about.pop("waiting", None)
        if self.waiting:
            self.about["waiting"] = list(self.waiting.values())

    def show(self) -> None:
        """At a readable pace, however fast the pieces come."""
        now = asyncio.get_running_loop().time()
        if now - self.published_at >= SHOW_EVERY_SECONDS:
            self.published_at = now
            self.publish()

    async def pump(self) -> None:
        try:
            async for event in self.agent.events():
                self.run.inbox.put_nowait(("event", event))
        finally:
            self.run.inbox.put_nowait(("end", None))

    def end(self, problem: str | None = None) -> None:
        """Interrupts the agent; its result is waited for, not for long."""
        self.problem = self.problem or problem
        if not self.ending:
            self.ending = self.run.closed = True
            self.agent.interrupt()

    async def play(self) -> None:
        asked = "".join(p["text"] for p in self.messages[-2]["parts"])
        if not self.resumed:
            asked = f"/dissect {asked}"
        elif self.declined:
            asked = DECLINED + asked
        await self.agent.start(self.resumed)
        self.agent.say(asked, str(uuid4()))
        pump = asyncio.create_task(self.pump())
        clock = asyncio.get_running_loop()
        deadline = clock.time() + float(self.settings.minutes) * 60
        try:
            await self.follow(clock, deadline)
            if self.told_result:  # its turn is over: it only has its session to write
                await self.agent.close()
        finally:
            self.agent.kill()
            pump.cancel()

    async def follow(self, clock: asyncio.AbstractEventLoop, deadline: float) -> None:
        """Until the turn that answers the last thing said is over."""
        while True:
            was_ending = self.ending
            try:
                left = max(deadline - clock.time(), 0.001)
                kind, value = await asyncio.wait_for(self.run.inbox.get(), left)
            except TimeoutError:
                if self.ending:
                    return
                self.end("time")
                kind = None
            if kind == "end":
                if not self.ending and not self.problem:
                    self.problem = "failed"
                return
            if kind == "stop":
                self.end()
            elif kind == "remark":
                self.waiting[value["id"]] = value
                self.wait()
                self.agent.say(value["parts"][0]["text"], value["id"])
                self.save()
            elif kind == "event" and self.take(value):
                return
            if self.ending and not was_ending:
                deadline = clock.time() + GRACE_SECONDS

    def take(self, event: dict) -> bool:
        """Reads one event of Claude Code. True when the run is over."""
        kind = event.get("type")
        if kind == "stream_event":
            self._piece(event["event"])
        elif kind == "system" and event.get("subtype") == "init":
            servers = {s["name"]: s["status"] for s in event.get("mcp_servers", ())}
            if servers.get("bergson") != "connected":
                self.problem = "mcp_down"
                return True  # before the model is paid to answer without the texts
            if event.get("apiKeySource", "none") != "none":
                self.about["key"] = True
        elif kind == "assistant":
            self._assistant(event)
        elif kind == "user":
            self._user(event)
        elif kind == "result":
            return self._result(event)
        return False

    def _piece(self, piece: dict) -> None:
        kind = piece.get("type")
        if kind == "content_block_start":
            block = piece["content_block"]
            self.speaking = ""
            if block["type"] == "tool_use" and block["name"].endswith("write_trace"):
                self.writing = (block["id"], "")
        elif kind == "content_block_delta":
            delta = piece["delta"]
            if delta["type"] == "text_delta":
                self.speaking += delta["text"]
                self.show()
            elif delta["type"] == "input_json_delta" and self.writing:
                self.writing = (self.writing[0], self.writing[1] + delta["partial_json"])
                self.show()
        elif kind == "message_start":
            self.writing = None  # a call cut in its middle is written again

    def _assistant(self, event: dict) -> None:
        if error := event.get("error"):
            self.problem = ERRORS.get(error, "failed")
            return
        if not self.reached:
            self.reached = True
            self.about["session"] = self.session
        for block in blocks(event):
            if block["type"] == "text":
                self.speaking = ""
                self.said = f"{self.said}\n\n{block['text']}" if self.said else block["text"]
                if self.reflection.telling:
                    self.read(block)
                continue
            if self.said and not self.reflection.telling:
                self.read({"type": "text", "text": self.said})
            self.said = ""
            if block["name"].endswith("write_trace"):
                self.written[block["id"]] = block["input"]
                self.writing = None
            self.read(block)
        self.save()

    def _user(self, event: dict) -> None:
        if event.get("isReplay") and (remark := self.waiting.pop(event.get("uuid"), None)):
            self._settle()
            self.about.pop("waiting", None)
            self.take_remark(remark)
            self.about["remark"] = True
            self.wait()
            self.save()
            return
        for block in blocks(event):
            if block["type"] != "tool_result":
                continue
            answer = tool_answer(block)
            given = self.written.pop(block["tool_use_id"], None)
            if given and answer is not None and "question" in given:
                self.unfinished = True
                if self.reflection.questions and self.reflection.telling:
                    # Another inquiry: a message of its own
                    self.last["status"] = "complete"
                    self.open_message()
                self.about["unfinished"] = True
            self.read(block)
            if answer is None and not self.settings.mcp_answers():
                self.end("mcp_down")
        if self.reflection.answer is not None and self.unfinished:
            write_text(self.last, self.reflection.answer)
            self.unfinished = self.about["unfinished"] = False
            self.about["answered"] = True
            if not self.waiting:  # it would only write its answer a second time
                self.end()
        self.save()

    def _settle(self) -> None:
        """What was said last is the answer, when none was written in the trace. In an inquiry cut
        short, it only says what the agent was at."""
        said = self.said or self.speaking
        cut = (self.run.stopped or self.problem) and self.reflection.telling
        if said and not cut and not self.about.get("answered"):
            write_text(self.last, said)
            if told := part(self.last, "reflection"):
                told["saying"] = None
        elif self.said and cut:
            self.reflection.pending = self.said
            self.reflection.keep_said()
        self.reflection.pending = None
        self.said = self.speaking = ""

    def _result(self, event: dict) -> bool:
        self.told_result = True
        if total := event.get("total_cost_usd"):
            # After a kill the count starts again from the last clean end
            self.about["cost"] = round(total - self.spent if total >= self.spent else total, 4)
            self.about["total"] = total
        self._settle()
        if str(event.get("subtype", "")) == "error_max_budget_usd":
            self.problem = self.problem or "budget"
        elif event.get("is_error") and not self.ending:
            self.problem = self.problem or "failed"
            self.about["detail"] = str(event.get("result") or event.get("errors"))[:300]
        # A remark come too late for this turn opens the next one
        return bool(self.ending or self.problem or not self.waiting)

    def finish(self) -> None:
        super().finish()
        self.written, self.writing = {}, None
        self._settle()
        while not self.run.inbox.empty():
            kind, value = self.run.inbox.get_nowait()
            if kind == "remark":
                self.waiting[value["id"]] = value
        self.wait()
        self.about["seconds"] = round(asyncio.get_running_loop().time() - self.started)
