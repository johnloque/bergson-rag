"""How the tool is used on this computer, for the page /suivi: what the conversations
(`src/api/models.py`) and the traces (`src/trace/store.py`) already keep, counted. Nothing is
written and nothing leaves the computer. What was not recorded is counted apart, never as a zero.

Tools, works and questions come from the traces, so from the inquiries alone: an answer given
without an inquiry leaves none. Cost and time come from the messages, so from the chat alone.
"""

from __future__ import annotations

import logging
import math
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from functools import lru_cache
from statistics import median

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from src.api.chat import runs
from src.api.db import get_session
from src.api.models import ChatMessageRow, Conversation
from src.api.runs import part
from src.api.schemas import (
    AnswerUse,
    DayActivity,
    MonitoringResponse,
    Outcomes,
    ToolUse,
    Trees,
    TreeShape,
    WorkUse,
)
from src.api.traces import get_trace_store
from src.corpus import PROCESSED
from src.ids import parse_passage_id
from src.lexicon.build import load_passages
from src.trace import view
from src.trace.starts import starts
from src.trace.store import JsonTraceStore
from src.works import WORKS

log = logging.getLogger(__name__)
router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@lru_cache(maxsize=1)
def _corpus() -> dict[str, int]:
    return dict(Counter(p["work"] for p in load_passages(PROCESSED)))


def get_corpus() -> dict[str, int]:
    """Passages of each work; empty when the prepared corpus is not there."""
    try:
        found = _corpus()
    except (OSError, ValueError, KeyError) as error:
        log.warning("the works are not measured: %s", error)
        return {}
    if not found:
        _corpus.cache_clear()  # it may be prepared later
    return found


def get_active() -> set[int]:
    """The conversations where the agent is answering."""
    return set(runs)


def local_day(at: datetime) -> date:
    """The base keeps UTC without saying it."""
    return (at if at.tzinfo else at.replace(tzinfo=UTC)).astimezone().date()


@dataclass
class TraceFacts:
    """What is counted of one trace."""

    trace_id: str
    finished: bool
    answered: bool
    passages: dict[str, set[str]]  # by stage
    cites: bool  # the trace keeps the citations of its answer
    calls: list[tuple[str, bool, int | None]]  # tool, failed, ms
    shape: TreeShape
    types: Counter
    untyped: int
    counter_checks: int
    starts: Counter
    verdicts: Counter
    hypotheses: int


def _depth(questions: list[dict]) -> int:
    parents = {q["id"]: q.get("parent") for q in questions}

    def level(id: str) -> int:
        steps = 0
        while (id := parents.get(id)) is not None and steps < len(parents):
            steps += 1
        return steps

    return max(map(level, parents), default=0)


def facts_of(trace: dict) -> TraceFacts:
    calls = trace["calls"]
    answered = [c for c in calls if not c.get("failed")]
    citations = (trace.get("answer") or {}).get("citations")
    found, opened = (
        {p for c in answered if c["tool"] == tool for p in c["returned"] or ()}
        for tool in ("search", "read_span")
    )
    cited = {c["passage"] for c in citations or ()}
    below = [q for q in trace["questions"] if q.get("parent")]
    asked = [q for q in below if q.get("kind") != "counter_check"]
    typed = [q["type"] for q in asked if q.get("type")]
    points = {id: start["points"] for id, start in starts(trace).items()}
    supposed = {q["id"] for q in trace["questions"] if q.get("hypothesis")}
    verdicts = [v["verdict"] for id, v in view.verdicts(trace).items() if id in supposed]
    return TraceFacts(
        trace_id=trace["trace_id"],
        finished=bool(trace.get("stop")),
        answered=bool(trace.get("answer")),
        passages={"read": found | opened | cited, "opened": opened, "cited": cited},
        cites=citations is not None,
        calls=[(c["tool"], bool(c.get("failed")), c.get("ms")) for c in calls],
        shape=TreeShape(questions=len(below), depth=_depth(trace["questions"])),
        types=Counter(typed),
        untyped=len(asked) - len(typed),
        counter_checks=len(below) - len(asked),
        # An older trace may give several points: the first, as in the display of the tree
        starts=Counter(points[q["id"]][0]["kind"] for q in below if points.get(q["id"])),
        verdicts=Counter(verdicts),
        hypotheses=len(supposed),
    )


def read_traces(store: JsonTraceStore, ids: Iterable[str]) -> tuple[list[TraceFacts], int]:
    """The facts of these traces, and how many could not be read."""
    facts, unreadable = [], 0
    for trace_id in ids:
        try:
            facts.append(facts_of(store.load(trace_id)))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            log.warning("trace %s not counted: %r", trace_id, error)
            unreadable += 1
    return facts, unreadable


@dataclass
class Answer:
    """What the agent did for one message sent: several messages when remarks came on the way."""

    conversation_id: int
    at: datetime
    last: dict | None = None  # the part `run` of its last message
    status: str = "interrupted"
    trace_ids: list[str] = field(default_factory=list)

    @property
    def replayed(self) -> bool:
        return (self.last or {}).get("engine") == "replay"


def answers_of(rows: list[ChatMessageRow], active: bool) -> list[Answer]:
    """The answers of one thread. A message keeps the id of the last inquiry of its thread: it tells
    one only while that inquiry has no answer yet. Cost and time are kept on the last message."""
    found: list[Answer] = []
    settled: set[str] = set()
    asked: ChatMessageRow | None = None
    for row in rows:
        if row.role != "assistant":
            asked = row
            continue
        about = part({"parts": row.parts}, "run") or {}
        goes_on = found and found[-1].last is not None and "seconds" not in found[-1].last
        if not (goes_on and (about.get("remark") or asked is None)):
            found.append(Answer(row.conversation_id, (asked or row).created_at))
        answer, asked = found[-1], None
        answer.last, answer.status = about, row.status or "interrupted"
        if row.trace_id and row.trace_id not in (*settled, *answer.trace_ids):
            answer.trace_ids.append(row.trace_id)
        if about.get("answered") and row.trace_id:
            settled.add(row.trace_id)
    if asked is not None:  # cut before the agent opened its message
        found.append(Answer(asked.conversation_id, asked.created_at, status="running"))
    if found and found[-1].status == "running" and not active:
        found[-1].status = "interrupted"
    return found


def outcome(trace: TraceFacts, told: Answer) -> str:
    """The trace says whether the inquiry was brought to its end, the chat why it was not."""
    if told.status == "running":
        return "running"
    if trace.answered or (told.last or {}).get("answered"):
        return "finished"
    if told.status == "failed":
        return "failed"
    if told.status in ("stopped", "interrupted"):
        return "interrupted"
    return "finished" if trace.finished else "unfinished"  # the first traces kept no answer


def _activity(
    conversations: Iterable[datetime], messages: Iterable[datetime], inquiries: Iterable[date]
) -> list[DayActivity]:
    counted = {
        "conversations": Counter(map(local_day, conversations)),
        "messages": Counter(map(local_day, messages)),
        "inquiries": Counter(inquiries),
    }
    days = sorted(set().union(*counted.values()))
    return [DayActivity(day=d, **{name: c[d] for name, c in counted.items()}) for d in days]


def _works(traces: list[TraceFacts], corpus: dict[str, int]) -> list[WorkUse]:
    met = {
        stage: Counter(parse_passage_id(p).work_id for t in traces for p in t.passages[stage])
        for stage in ("read", "opened", "cited")
    }
    return [
        WorkUse(
            work_id=id,
            title=work.title,
            year=work.year,
            passages=corpus.get(id),
            **{stage: counts[id] for stage, counts in met.items()},
        )
        for id, work in WORKS.items()
    ]


ENOUGH_FOR_P95 = 20  # under it, the 95th percentile is only the slowest call


def _p95(times: list[int]) -> int | None:
    """The time that 95 calls of 100 do not exceed: a time measured, not one between two."""
    if len(times) < ENOUGH_FOR_P95:
        return None
    return sorted(times)[math.ceil(len(times) * 95 / 100) - 1]


def _tools(traces: list[TraceFacts]) -> list[ToolUse]:
    calls: dict[str, list[tuple[bool, int | None]]] = {}
    for tool, failed, ms in (call for t in traces for call in t.calls):
        calls.setdefault(tool, []).append((failed, ms))
    used = []
    for tool, made in calls.items():
        times = [ms for failed, ms in made if ms is not None and not failed]
        used.append(
            ToolUse(
                tool=tool,
                calls=len(made),
                failed=sum(failed for failed, _ in made),
                timed=len(times),
                median_ms=median(times) if times else None,
                p95_ms=_p95(times),
            )
        )
    return sorted(used, key=lambda t: (-t.calls, t.tool))


def _trees(traces: list[TraceFacts]) -> Trees:
    def total(of: Callable[[TraceFacts], Counter]) -> Counter:
        return sum(map(of, traces), Counter())

    trees = [t for t in traces if t.shape.questions]
    begun, judged = total(lambda t: t.starts), total(lambda t: t.verdicts)
    return Trees(
        shapes=[t.shape for t in trees],
        types=dict(sorted(total(lambda t: t.types).items())),
        untyped=sum(t.untyped for t in trees),
        counter_checks=sum(t.counter_checks for t in trees),
        trees_with_counter_check=sum(t.counter_checks > 0 for t in trees),
        starts=dict(begun),
        starts_unrecorded=sum(t.shape.questions for t in trees) - begun.total(),
        verdicts=dict(judged),
        verdicts_unrecorded=sum(t.hypotheses for t in traces) - judged.total(),
    )


@router.get("", response_model=MonitoringResponse)
def read_monitoring(
    since: date | None = None,
    until: date | None = None,
    session: Session = Depends(get_session),
    store: JsonTraceStore = Depends(get_trace_store),
    corpus: dict[str, int] = Depends(get_corpus),
    active: set[int] = Depends(get_active),
) -> MonitoringResponse:
    order = (ChatMessageRow.conversation_id, ChatMessageRow.rank)
    threads: dict[int, list[ChatMessageRow]] = {}
    for row in session.exec(select(ChatMessageRow).order_by(*order)):
        threads.setdefault(row.conversation_id, []).append(row)
    # A conversation without a message is a search of the former interface
    opened = [c.created_at for c in session.exec(select(Conversation)) if c.id in threads]
    sent = [r.created_at for rows in threads.values() for r in rows if r.role == "user"]
    answers = [a for id, rows in threads.items() for a in answers_of(rows, id in active)]
    days = [local_day(at) for at in (*opened, *sent, *(a.at for a in answers))]

    def within(at: datetime) -> bool:
        day = local_day(at)
        return (since is None or since <= day) and (until is None or day <= until)

    opened, sent = [at for at in opened if within(at)], [at for at in sent if within(at)]
    answers = [a for a in answers if within(a.at)]
    live = [a for a in answers if not a.replayed]
    # The other traces were made outside the chat: trials, or an agent the reader runs elsewhere
    told = {id: answer for answer in live for id in answer.trace_ids}
    traces, unreadable = read_traces(store, told)
    ends = Counter(outcome(t, told[t.trace_id]) for t in traces)
    return MonitoringResponse(
        today=datetime.now().date(),
        first_day=min(days, default=None),
        activity=_activity(opened, sent, (local_day(told[t.trace_id].at) for t in traces)),
        inquiries=len(traces),
        inquiries_with_citations=sum(t.cites for t in traces),
        unreadable_traces=unreadable,
        works=_works(traces, corpus),
        tools=_tools(traces),
        trees=_trees(traces),
        answers=[
            AnswerUse(
                conversation_id=a.conversation_id,
                at=a.at.replace(tzinfo=UTC),
                inquiry=bool(a.trace_ids),
                status=a.status,
                problem=(a.last or {}).get("problem"),
                cost=(a.last or {}).get("cost"),
                seconds=(a.last or {}).get("seconds"),
            )
            for a in live
        ],
        replays=len(answers) - len(live),
        outcomes=Outcomes(**ends),
    )
