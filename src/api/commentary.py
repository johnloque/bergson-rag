"""What Claude makes of the figures of use. A button of the page /suivi asks for it, never the page
by itself, since it costs. The agent gets the figures the page shows and nothing else: no question,
no answer, no name of a conversation. It has no tool.

A comment is kept, outside the repository, with a digest of what it was written from: it comes back
with the same figures, and no longer shows once they have changed.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
from collections import Counter
from datetime import UTC, date, datetime
from pathlib import Path
from statistics import median
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ValidationError

from src.api.agent import Agent, ClaudeCode
from src.api.chat import ENGINE_VARIABLE
from src.api.monitoring import read_monitoring
from src.api.runs import ERRORS
from src.api.schemas import MonitoringResponse

router = APIRouter(prefix="/monitoring/comment", tags=["monitoring"])

PROMPT = Path(__file__).with_name("commentary.md")
BUDGET_USD = "0.5"
SECONDS = 180
KEPT = 30
# As on the page (frontend/src/monitoring/figures.ts)
ENOUGH_PASSAGES, ENOUGH_INQUIRIES = 50, 10


class Sections(BaseModel):
    """Null where Claude had nothing useful to say."""

    books: str | None
    time: str | None
    tools: str | None
    trees: str | None
    cost: str | None
    endings: str | None


class Comment(BaseModel):
    sections: Sections
    at: datetime
    model: str
    cost: float | None


class CommentState(BaseModel):
    """`problem`: what keeps Claude from being asked, `no_engine` when the chat has none."""

    comment: Comment | None
    problem: Literal["no_engine", "claude_missing"] | None


SCHEMA = {
    "type": "object",
    "properties": {name: {"type": ["string", "null"]} for name in Sections.model_fields},
    "required": list(Sections.model_fields),
    "additionalProperties": False,
}


def get_settings() -> ClaudeCode:
    return ClaudeCode()


def problem_of(settings: ClaudeCode) -> str | None:
    """The search in the texts may be off: it is not used here."""
    if os.environ.get(ENGINE_VARIABLE) != "claude":
        return "no_engine"
    return None if settings.launcher() else "claude_missing"


def _books(figures: MonitoringResponse) -> list[dict]:
    corpus = sum(w.passages or 0 for w in figures.works)
    measured = all(w.passages is not None for w in figures.works) and corpus
    led = {"read": figures.inquiries, "cited": figures.inquiries_with_citations}
    totals = {stage: sum(getattr(w, stage) for w in figures.works) for stage in led}
    books = []
    for work in figures.works:
        book = {"title": work.title, "year": work.year, "read": work.read}
        if figures.inquiries_with_citations:
            book["cited"] = work.cited
        if measured:
            book["corpus_percent"] = round(100 * work.passages / corpus)
            for stage, total in totals.items():
                if total >= ENOUGH_PASSAGES and led[stage] >= ENOUGH_INQUIRIES:
                    book[f"{stage}_percent"] = round(100 * getattr(work, stage) / total)
        books.append(book)
    return books


def told(figures: MonitoringResponse, since: date | None, until: date | None) -> dict:
    """All that is sent. No date of the day: the same figures give the same digest tomorrow."""

    def spent(inquiry: bool) -> dict:
        answers = [a for a in figures.answers if a.inquiry is inquiry]
        costs = [a.cost for a in answers if a.cost is not None]
        times = [a.seconds for a in answers if a.seconds is not None]
        return {
            "answers": len(answers),
            "dollars": {
                "recorded": len(costs),
                "total": round(sum(costs), 2),
                "median": round(median(costs), 2) if costs else None,
            },
            "seconds": {
                "recorded": len(times),
                "total": round(sum(times)),
                "median": round(median(times)) if times else None,
            },
        }

    trees = figures.trees.model_dump(exclude={"shapes"})
    for kind in ("questions", "depth"):
        counts = [getattr(shape, kind) for shape in figures.trees.shapes]
        trees[kind] = {"total": sum(counts), "median": median(counts)} if counts else None
    return {
        "period": {"from": str(since or figures.first_day), "to": str(until) if until else "now"},
        "inquiries": figures.inquiries,
        "inquiries_with_citations": figures.inquiries_with_citations,
        "replays": figures.replays,
        "books": _books(figures),
        "time": [day.model_dump(mode="json") for day in figures.activity[-120:]],
        "tools": [tool.model_dump() for tool in figures.tools],
        "trees": {"count": len(figures.trees.shapes), **trees},
        "cost": {"with_inquiry": spent(True), "direct": spent(False)},
        "endings": {
            "inquiries": figures.outcomes.model_dump(),
            "answers": dict(Counter(a.status for a in figures.answers)),
            "failures": dict(Counter(a.problem or "unrecorded" for a in figures.answers
                                     if a.status == "failed")),
        },
    }  # fmt: skip


def digest_of(data: dict) -> str:
    whole = PROMPT.read_text(encoding="utf-8") + json.dumps(data, sort_keys=True)
    return hashlib.sha256(whole.encode()).hexdigest()


def _file(settings: ClaudeCode) -> Path:
    return settings.home / "commentaires.json"


def _kept(settings: ClaudeCode) -> dict[str, dict]:
    try:
        kept = json.loads(_file(settings).read_text(encoding="utf-8"))
        return kept if isinstance(kept, dict) else {}
    except (OSError, ValueError):
        return {}


def find(settings: ClaudeCode, digest: str) -> Comment | None:
    try:
        return Comment.model_validate(_kept(settings)[digest])
    except (KeyError, ValidationError):
        return None


def keep(settings: ClaudeCode, digest: str, comment: Comment) -> None:
    kept = {k: v for k, v in _kept(settings).items() if k != digest}
    kept[digest] = comment.model_dump(mode="json")
    file = _file(settings)
    file.parent.mkdir(parents=True, exist_ok=True)
    temporary = file.with_suffix(".tmp")
    latest = dict(list(kept.items())[-KEPT:])
    temporary.write_text(json.dumps(latest, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(temporary, file)


class Commentator(Agent):
    """One turn of Claude Code, with no tool, no server and no session kept."""

    def _command(self, resumed: bool) -> list[str]:
        return [
            *(self.settings.launcher() or [self.settings.program]), "-p",
            "--model", self.settings.model, "--effort", "low",
            "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
            "--system-prompt", PROMPT.read_text(encoding="utf-8"),
            "--json-schema", json.dumps(SCHEMA),
            "--tools", "", "--strict-mcp-config", "--setting-sources", "project",
            "--no-session-persistence", "--max-budget-usd", BUDGET_USD,
        ]  # fmt: skip


async def write(settings: ClaudeCode, data: dict) -> Comment:
    """Asks once. Raises 502 with a code the page words."""
    agent, problem = Commentator(settings, str(uuid4())), "failed"
    await agent.start(resumed=False)
    try:
        agent.say(json.dumps(data, ensure_ascii=False), str(uuid4()))
        async with asyncio.timeout(SECONDS):
            async for event in agent.events():
                if event.get("type") == "assistant" and event.get("error"):
                    problem = ERRORS.get(event["error"], "failed")
                if event.get("type") != "result":
                    continue
                if event.get("subtype") == "error_max_budget_usd":
                    problem = "budget"
                if event.get("is_error") or not event.get("structured_output"):
                    break
                return Comment(
                    sections=Sections.model_validate(event["structured_output"]),
                    at=datetime.now(UTC),
                    model=settings.model,
                    cost=event.get("total_cost_usd"),
                )
    except TimeoutError:
        problem = "time"
    except ValidationError:
        problem = "failed"
    finally:
        agent.kill()
    raise HTTPException(502, problem)


# By digest: a second click, or a second page, waits for the comment already asked.
_asked: dict[str, asyncio.Task[Comment]] = {}


async def _write_and_keep(settings: ClaudeCode, digest: str, data: dict) -> Comment:
    try:
        comment = await write(settings, data)
        keep(settings, digest, comment)
        return comment
    finally:
        _asked.pop(digest, None)


@router.get("", response_model=CommentState)
def read_comment(
    since: date | None = None,
    until: date | None = None,
    figures: MonitoringResponse = Depends(read_monitoring),
    settings: ClaudeCode = Depends(get_settings),
) -> CommentState:
    """What is kept for these figures. Asks nothing of Claude."""
    digest = digest_of(told(figures, since, until))
    return CommentState(comment=find(settings, digest), problem=problem_of(settings))


@router.post("", response_model=CommentState)
async def ask_comment(
    since: date | None = None,
    until: date | None = None,
    figures: MonitoringResponse = Depends(read_monitoring),
    settings: ClaudeCode = Depends(get_settings),
) -> CommentState:
    if problem := problem_of(settings):
        raise HTTPException(503, problem)
    data = told(figures, since, until)
    digest = digest_of(data)
    comment = find(settings, digest)
    if comment is None:
        if digest not in _asked:
            _asked[digest] = asyncio.create_task(_write_and_keep(settings, digest, data))
        # The page may be closed: what is paid for is still kept
        comment = await asyncio.shield(_asked[digest])
    return CommentState(comment=comment, problem=None)
