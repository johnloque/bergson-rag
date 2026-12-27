"""From the messages of an agent running dissect to the reflection shown in the thread: the types of
the question, then each question with its hypothesis, the calls made for it, what was found and the
verdict. Reads the stream of `claude -p --output-format stream-json`, live or recorded.

What the agent writes (`write_trace`) is told once the server has accepted it: a refused trace is
written again, and would appear twice. While it is written, `with_draft` tells it apart, marked
`draft`. Nothing is worded here; a call names its question, or none.

A passage is told by its id. `passages` gives the reference of each one met so far, and `on` the
passages a note names as its support: a display needs both to read the short ids the agent writes
(`s5_p22`), which several works may share.
"""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Iterator
from typing import Any

from pydantic_core import from_json

from src.api.references import reference
from src.trace.starts import points
from src.works import WORKS

ROOT = "q0"
# Citations shown on demand under a call; the texts themselves are never sent.
LISTED = 12
_PAGES = re.compile(r"\bp\. ([^\[\]]+?) \[")


def blocks(event: dict) -> Iterator[dict]:
    """The text, tool_use and tool_result blocks of one event of the stream."""
    if event.get("type") in ("assistant", "user"):
        content = event["message"]["content"]
        if isinstance(content, list):
            yield from (b for b in content if b["type"] in ("text", "tool_use", "tool_result"))


def tool_answer(block: dict) -> dict | None:
    """The answer of a tool, or None when it failed."""
    content = block.get("content")
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content)
    if block.get("is_error"):
        return None
    try:
        answer = json.loads(content or "")
    except json.JSONDecodeError:
        return None
    return answer if isinstance(answer, dict) else None


def _works(work_ids: list[str] | None) -> list[str]:
    return [WORKS[w].title if w in WORKS else w for w in work_ids or ()]


def _met(answer: Any) -> Iterator[tuple[str, str | None]]:
    """Each passage an answer names, wherever it stands in it, and its pages when it is cited: a
    lexical tool only points to a passage."""
    if isinstance(answer, dict):
        if passage := answer.get("passage_id"):
            pages = _PAGES.search(answer.get("citation") or "")
            yield passage, pages and pages[1]
        answer = list(answer.values())
    if isinstance(answer, list):
        for inner in answer:
            yield from _met(inner)


def _noted(move: dict) -> dict:
    supports = [*(move.get("rests_on") or ())]
    supports += (s for v in move.get("verdicts") or () for s in v.get("rests_on") or ())
    named = [s["passage"] for s in supports if isinstance(s, dict) and "passage" in s]
    named += move.get("passages") or ()
    return {"note": move["note"], "on": list(dict.fromkeys(named))}


def steps(tool: str, given: dict) -> list[dict]:
    """One step per query of a `search`, one for any other tool."""
    if tool == "search":
        return [
            {
                "tool": tool,
                "question": query.get("question_id"),
                "about": query["query"],
                "works": _works(query.get("work_ids")),
            }
            for query in given.get("queries", ())
        ]
    return [
        {
            "tool": tool,
            "question": given.get("question_id"),
            "about": given.get("term") or ", ".join(given.get("terms") or ()),
            "works": _works(given.get("work_ids")),
            **({"mode": given["mode"]} if given.get("mode") else {}),
            **({"why": given["looking_for"]} if given.get("looking_for") else {}),
        }
    ]


def outcome(tool: str, answer: dict | None, rank: int = 0) -> dict:
    """What a step gave: `count` things of a `unit`, some of them named."""
    if answer is None:
        return {"failed": True}
    if tool == "search":
        search = answer["searches"][rank]
        found = [p for p in answer["passages"] if search["id"] in p.get("ranks", ())]
        return {
            "count": search["found"],
            "unit": "passage",
            "named": [p["passage_id"] for p in found[:LISTED]],
        }
    if tool == "read_span":
        return {"count": 1, "unit": "passage", "named": [answer["passage_id"]]}
    if tool == "lexical_field":
        groups = answer.get("groups", ())
        words = [*answer.get("neighbours", ()), *(w for g in groups for w in g.get("words", ()))]
        words += answer.get("alone", ())
        return {
            "count": len(words),
            "unit": "word",
            "named": [w["word"] for w in words[:LISTED]],
        }
    if tool == "uses_by_work":
        works = answer.get("works", ())
        named = [f"{_works([w['work_id']])[0]} ({w['occurrences']})" for w in works[:LISTED]]
        return {"count": len(works), "unit": "work", "named": named}
    if tool == "sort_uses":
        return {"count": len(answer.get("groups", ())), "unit": "group", "named": []}
    return {"count": 0, "unit": "done", "named": []}


# A step: its message, its question in the message, its rank in the question.
Place = tuple[int, int, int]


class Reflection:
    """Writes into `messages`, the thread. The last message is the one being written. A question met
    again after a remark is taken up under it, marked `again`."""

    def __init__(self, messages: list[dict]) -> None:
        self.messages = messages
        self.drafting = False
        self.questions: dict[str, dict] = {}
        self.passages: dict[str, dict] = {}
        self.trace_id: str | None = None
        # Of the message being written: its place, and that of each question in it.
        self.at = -1
        # By message, where its reflection stands among its parts.
        self.parts: dict[int, int] = {}
        self.places: dict[str, int] = {}
        # Calls in progress: their tool, their arguments, and the place of each of their steps.
        self.calls: dict[str, tuple[str, dict, list[Place]]] = {}
        # What a later question may start from, by its id in the trace.
        self.told: dict[str, dict[str, dict]] = {"moves": {}, "relations": {}, "calls": {}}
        self.answer: str | None = None
        # The last words of the agent, until a call tells that they were not its answer.
        self.pending: str | None = None

    def remember(self, messages: list[dict]) -> None:
        """What earlier messages of the thread told of the inquiry the agent takes up again."""
        for message in messages:
            for data in (p["data"] for p in message["parts"] if p.get("name") == "reflection"):
                if message.get("trace_id") != self.trace_id:
                    self.questions = {}
                self.trace_id = message.get("trace_id")
                self.passages |= copy.deepcopy(data["passages"])
                for question in (q for q in data["questions"] if not q["again"]):
                    kind = "counter_check" if question["counter"] else None
                    self.questions[question["id"]] = {**question, "kind": kind, "shown": True}

    @property
    def telling(self) -> bool:
        """The message being written already tells something."""
        return self.at == len(self.messages) - 1

    def with_draft(self, given: dict) -> tuple[list[dict], str | None]:
        """The messages and the answer, were the server to accept what is being written."""
        ahead = copy.deepcopy(self)
        # Another inquiry in the same thread: it gets a message of its own once accepted
        if "question" not in given or not ahead.questions:
            ahead.drafting = True
            ahead.answer = None
            # The agent may write its findings before the questions they are about
            known = {*ahead.questions, *(q["id"] for q in given.get("questions") or ())}
            moves = [m for m in given.get("moves") or () if m.get("question", ROOT) in known]
            ahead._written({**given, "moves": moves})
        return ahead.messages, ahead.answer if ahead.drafting else None

    def _data(self, message: int) -> dict:
        return self.messages[message]["parts"][self.parts[message]]["data"]

    def _shown(self) -> Any:
        if self.at != len(self.messages) - 1:
            self.at, self.places = len(self.messages) - 1, {}
            data = {
                "types": [],
                "questions": [],
                "aside": [],
                "saying": None,
                "passages": {**self.passages},
            }
            parts = self.messages[self.at]["parts"]
            self.parts[self.at] = len(parts)
            parts.append({"type": "data", "name": "reflection", "data": data})
        return self._data(self.at)

    def _question(self, question: str | None) -> Any:
        question = question if question in self.questions else ROOT
        shown = self._shown()["questions"]
        if question in self.places:
            return shown[self.places[question]]
        known = self.questions.get(question, {"id": question, "parent": None, "text": ""})
        again = known.get("shown", False)
        self.questions[question] = {**known, "shown": True}
        self.places[question] = len(shown)
        shown.append(
            {
                "id": question,
                "parent": known["parent"],
                "text": known["text"],
                "type": known.get("type"),
                "counter": known.get("kind") == "counter_check",
                "work": next(iter(_works([known["work"]])), None) if known.get("work") else None,
                "start": known.get("start"),
                "hypothesis": None if again else known.get("hypothesis"),
                "again": again,
                "steps": [],
                "found": [],
                "conclusion": None,
                "verdict": None,
                **({"draft": True} if known.get("draft") else {}),
            }
        )
        return shown[self.places[question]]

    def _step(self, place: Place) -> Any:
        message, question, step = place
        return self._data(message)["questions"][question]["steps"][step]

    def read(self, block: dict) -> None:
        if block["type"] == "text":
            # The agent says its answer again after writing it in the trace.
            if self.answer is None:
                before = f"{self.pending}\n\n" if self.pending else ""
                self.pending = before + block["text"]
                if self.telling:
                    self._shown()["saying"] = block["text"]
        elif block["type"] == "tool_result":
            self._close(block["tool_use_id"], tool_answer(block))
        else:
            self._open(block["id"], block["name"].split("__")[-1], block["input"])

    def keep_said(self) -> None:
        """What the agent said before going on stays in the thread, at its place."""
        if self.pending:
            said = {"type": "data", "name": "said", "data": {"text": self.pending}}
            self.messages[-1]["parts"].append(said)
            if self.telling:
                self._shown()["saying"] = None
        self.pending = None

    def _open(self, call: str, tool: str, given: dict) -> None:
        self.keep_said()
        if tool == "Skill":  # opens the method: nothing is looked for in the texts
            return
        opened: list[Place] = []
        if tool != "write_trace":
            for step in steps(tool, given):
                block = self._question(step.pop("question"))
                opened.append((self.at, self.places[block["id"]], len(block["steps"])))
                block["steps"].append({**step, "outcome": None})
        self.calls[call] = (tool, given, opened)

    def _close(self, call: str, answer: dict | None) -> None:
        if call not in self.calls:
            return
        tool, given, opened = self.calls.pop(call)
        if tool == "write_trace":
            if answer is not None:
                self.trace_id = answer.get("trace_id") or self.trace_id
                self._written(given)
            return
        if answer and answer.get("call_id"):
            # Its counts only: the whole is copied at each draft
            counts = {k: answer[k] for k in ("occurrences", "works") if k in answer}
            counts["groups"] = [
                {"occurrences": g.get("occurrences")} for g in answer.get("groups", ())
            ]
            if isinstance(counts.get("works"), list):
                counts["works"] = [{k: w[k] for k in ("work_id", "occurrences")}
                                   for w in counts["works"]]  # fmt: skip
            self.told["calls"][answer["call_id"]] = {
                "tool": tool, "arguments": given, "result": counts}  # fmt: skip
        self._meet(answer, {self.at, *(message for message, _, _ in opened)})
        for rank, place in enumerate(opened):
            step = self._step(place)
            step["outcome"] = outcome(tool, answer, rank)

    def _meet(self, answer: dict | None, shown: set[int]) -> None:
        for passage, pages in _met(answer):
            known = self.passages.get(passage)
            if known and (known["pages"] or not pages):
                continue
            self.passages[passage] = reference(passage, pages).model_dump()
            for message in shown:
                self._data(message)["passages"][passage] = {**self.passages[passage]}

    def interrupt(self) -> None:
        for _, _, opened in self.calls.values():
            for place in opened:
                self._step(place)["outcome"] = {"interrupted": True}
        self.calls = {}

    def _noted(self, move: dict) -> dict:
        return {**_noted(move), **({"draft": True} if self.drafting else {})}

    def _start(self, move: dict) -> dict:
        found = points(move, self.told["moves"], self.told["relations"], self.told["calls"])
        return {"note": move["note"], "points": found}

    def _written(self, given: dict) -> None:
        if "question" in given:
            self.questions = {}
            self.told = {"moves": {}, "relations": {}, "calls": {}}
            self._shown()["types"] = given.get("types") or []
            self.questions[ROOT] = {
                "id": ROOT,
                "parent": None,
                "text": given["question"],
                "hypothesis": given.get("hypothesis"),
            }
            self._question(ROOT)
        moves = given.get("moves") or []
        # A finding written once the sub-questions were at work comes after them, not before.
        unfolded = {q.get("parent") for q in self.questions.values()}
        for part in ("moves", "relations"):
            self.told[part] |= {i["id"]: i for i in given.get(part) or () if i.get("id")}
        start = {m["creates"]: self._start(m) for m in moves if m.get("creates")}
        for question in given.get("questions") or ():
            if question["id"] not in self.questions:
                self.questions[question["id"]] = {
                    **question,
                    "parent": question.get("parent") or ROOT,
                    "start": start.get(question["id"]),
                    "draft": self.drafting,
                }
                self._question(question["id"])
        for move in moves:
            self._move(move, unfolded)
        if written := given.get("answer"):
            self._shown()["saying"] = None
            self.answer = "\n\n".join(part["text"] for part in written["parts"])

    def _move(self, move: dict, unfolded: set[str | None]) -> None:
        kind, noted = move["kind"], self._noted(move)
        if kind == "sets_aside":
            self._shown()["aside"].append(noted)
        elif kind == "answers":
            self._question(move.get("question"))["conclusion"] = noted
        elif kind != "raises":  # shown with the question it creates
            about = move.get("question") or next(iter(move.get("questions") or ()), None)
            block = self._question(about)
            late = block["id"] in unfolded
            block["found"].append({"kind": kind, **noted, "late": late})
        for verdict in move.get("verdicts") or ():
            if verdict["question"] in self.questions:
                block = self._question(verdict["question"])
                block["verdict"] = verdict["verdict"]
                if self.drafting:
                    block["verdict_draft"] = True


def drafted(written: str) -> dict:
    """What can be told of a `write_trace` call from its input so far: whole questions and moves,
    and the answer as it comes."""
    try:
        return json.loads(written)
    except json.JSONDecodeError:
        pass
    try:
        given = from_json(written, allow_partial="trailing-strings")
    except ValueError:
        return {}
    if not isinstance(given, dict) or not given:
        return {}
    last = next(reversed(given))  # the only field still being written
    told = {
        k: v
        for k, v in given.items()
        if k in ("questions", "moves", "relations") and isinstance(v, list)
    }
    if last in told:
        told[last] = told[last][:-1]
    if "question" in given and last not in ("question", "hypothesis"):
        told |= {k: given[k] for k in ("question", "types", "hypothesis") if k in given}
    if isinstance(answer := given.get("answer"), dict) and isinstance(answer.get("parts"), list):
        parts = [p for p in answer["parts"] if isinstance(p, dict) and p.get("text")]
        if parts:
            told["answer"] = {"parts": parts}
    return told
