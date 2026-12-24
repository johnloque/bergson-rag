"""MCP server: `search` and `read_span` over the retrieval engine, and
`write_trace`, the only tool that writes (dec-trace-format). No LLM.

Usage: uv run --group mcp python -m src.mcp_server.main [--http] [--port 8200] [--log calls.jsonl]
  [--traces data/traces]
Requires Qdrant running with the built index. Over stdio, stdout carries the
protocol: never print to it.

--log appends one JSON line per tool call (spike S11): the tool, its arguments,
the passage ids returned and the time taken. Over HTTP, an X-Run-Id request
header tags each line with the run that made the call.

Given a trace_id and a question_id, search and read_span are logged in that
trace by the server itself, so the trace says which question led to which call
and the quote check knows which passages the agent was given.
"""

from __future__ import annotations

import argparse
import json
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field
from qdrant_client import models

from src.api.dependencies import (
    COLLECTION_NAME,
    get_dense_embedder,
    get_qdrant_client,
    get_reranker,
    get_sparse_embedder,
)
from src.ids import CORPUS_ID
from src.mcp_server.spans import Span, cut
from src.retrieval.filtering import filtered_hybrid_search
from src.retrieval.reranking import DEFAULT_RERANK_CANDIDATES, rerank
from src.trace.model import Move, Question, Relation, Stop
from src.trace.service import MAX_CALLS, TraceError, TraceService
from src.trace.store import JsonTraceStore
from src.works import WORKS, resolve_paragraph_metadata

MAX_RESULTS = 10
# 97% of the passages are shorter and come back whole. Picking the window closest
# to the question kept the key sentence no more often than the beginning.
MAX_WORDS = 800

INSTRUCTIONS = (
    "Passages from the works of Henri Bergson, in French. search returns whole passages, except "
    "the long ones, cut after 800 words: read the rest with read_span when you rely on them. Quote "
    "only text returned by these tools, word for word, and give the passage_id of every quote in "
    "square brackets, e.g. [bergson_1907_EC_s3_p15]. If the passages do not answer the question, "
    "say so. To keep the trace of a reasoning, open it with write_trace, then pass its trace_id "
    "and the question_id each call serves to search and read_span; the server logs those calls. "
    f"At most {MAX_CALLS} search calls per trace."
)
TRACES = Path("data/traces")

# One model call at a time, and no double loading between warm-up and a first call.
_engine_lock = threading.Lock()
_log_lock = threading.Lock()
_call_log: Path | None = None


server = MCPServer("bergson", instructions=INSTRUCTIONS, log_level="WARNING")
READ_ONLY = ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False)
WRITES = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False
)
TraceId = Annotated[
    str | None, Field(description="Log this call in the trace opened with write_trace")
]
QuestionId = Annotated[
    str | None, Field(description="With trace_id: the question of the tree this call serves")
]


class SpanOut(BaseModel):
    passage_id: str
    citation: str = Field(description="Reference to show next to a quote")
    text: str = Field(description="Verbatim text")
    start_word: int
    end_word: int = Field(description="Exclusive; pass it as start_word to read on")
    total_words: int
    truncated: bool = Field(description="True if the passage has more text before or after")


class SearchOut(BaseModel):
    results: list[SpanOut] = Field(description="Best passage first")
    call_id: str | None = Field(default=None, description="Id of this call in the trace")


class ReadSpanOut(SpanOut):
    call_id: str | None = Field(default=None, description="Id of this call in the trace")


class TraceOut(BaseModel):
    trace_id: str
    added: list[str] = Field(description="Ids stored by this call")
    calls: int = Field(description="Search calls counted so far")
    calls_left: int
    open_questions: list[str] = Field(description="Questions no move has resolved or reshaped")
    unaccounted_passages: list[str] = Field(
        description="Returned passages not yet used in a relation or quote, nor set aside"
    )
    closed: bool


def passage_payload(passage_id: str) -> dict | None:
    points, _ = get_qdrant_client().scroll(
        COLLECTION_NAME,
        scroll_filter=models.Filter(
            must=[
                models.FieldCondition(
                    key="paragraph_ids", match=models.MatchValue(value=passage_id)
                )
            ]
        ),
        limit=1,
        with_payload=True,
    )
    return points[0].payload if points else None


def passage_text(passage_id: str) -> str | None:
    payload = passage_payload(passage_id)
    return payload["text"] if payload else None


traces = TraceService(JsonTraceStore(TRACES), passage_text, CORPUS_ID)


def begin_traced(trace_id: str | None, question_id: str | None, tool: str, arguments: dict):
    """Reserve the call in its trace, if any; returns its id."""
    if trace_id is None:
        if question_id is not None:
            raise ToolError("question_id goes with a trace_id")
        return None
    if question_id is None:
        raise ToolError("a traced call names the question it serves (question_id)")
    try:
        return traces.begin_call(trace_id, question_id, tool, arguments)
    except TraceError as error:
        raise ToolError(str(error)) from error


def log_call(
    ctx: Context, tool: str, arguments: dict, passage_ids: list[str], started: float
) -> None:
    """Append one line to the call log, if there is one. Never raises into the tool."""
    if _call_log is None:
        return
    try:
        headers = ctx.headers or {}
    except ValueError:  # no request context, e.g. a direct call in a test
        headers = {}
    line = {
        "time": datetime.now(UTC).isoformat(timespec="milliseconds"),
        "run": headers.get("x-run-id"),
        "corpus_id": CORPUS_ID,
        "tool": tool,
        "arguments": arguments,
        "passage_ids": passage_ids,
        "ms": round((time.perf_counter() - started) * 1000),
    }
    with _log_lock, _call_log.open("a", encoding="utf-8") as log:
        log.write(json.dumps(line, ensure_ascii=False) + "\n")


def span_fields(span: Span) -> dict:
    return {**vars(span), "truncated": span.end_word - span.start_word < span.total_words}


def citation(work_id: str, passage_id: str, page_start: dict, page_end: dict) -> str:
    meta = resolve_paragraph_metadata(work_id, passage_id)
    first, last = page_start["display"], page_end["display"]
    pages = f"p. {first}" if first == last else f"p. {first}-{last}"
    text = f"« {meta.text_title} » ({meta.text_year}), " if meta.text_title else ""
    return f"Bergson, {text}{meta.work_title} ({meta.work_year}), {pages} [{passage_id}]"


@server.tool(annotations=READ_ONLY)
def search(
    query: Annotated[str, Field(min_length=1, description="Question or keywords, in French")],
    k: Annotated[int, Field(ge=1, le=MAX_RESULTS, description="Number of passages")] = 5,
    work_ids: Annotated[
        list[str] | None, Field(description=f"Limit to these works: {', '.join(WORKS)}")
    ] = None,
    trace_id: TraceId = None,
    question_id: QuestionId = None,
    ctx: Context = None,
) -> SearchOut:
    """Find the passages of Bergson most relevant to a question. A passage over 800 words is cut to
    its beginning (truncated is true); read_span gives the rest."""
    started = time.perf_counter()
    unknown = sorted(set(work_ids or ()) - set(WORKS))
    if unknown:
        raise ToolError(f"Unknown work_ids {unknown}. Known: {list(WORKS)}")
    arguments = {"query": query, "k": k, "work_ids": work_ids}
    call_id = begin_traced(trace_id, question_id, "search", arguments)
    passage_ids = None
    try:
        with _engine_lock:
            candidates = filtered_hybrid_search(
                get_qdrant_client(),
                query,
                dense_embedder=get_dense_embedder(),
                sparse_embedder=get_sparse_embedder(),
                limit=DEFAULT_RERANK_CANDIDATES,
                work_ids=work_ids or None,
            )
            ranked = rerank(query, candidates, get_reranker())[:k]
        passage_ids = [c.paragraph_ids[0] for c in ranked]
    finally:
        if call_id:
            traces.end_call(trace_id, call_id, passage_ids)
    log_call(ctx, "search", arguments, passage_ids, started)
    return SearchOut(
        call_id=call_id,
        results=[
            SpanOut(
                passage_id=c.paragraph_ids[0],
                citation=citation(c.work_id, c.paragraph_ids[0], c.page_start, c.page_end),
                **span_fields(cut(c.text, 0, MAX_WORDS)),
            )
            for c in ranked
        ],
    )


@server.tool(annotations=READ_ONLY)
def read_span(
    passage_id: Annotated[
        str, Field(description="As returned by search, e.g. bergson_1907_EC_s3_p15")
    ],
    start_word: Annotated[int, Field(ge=0, description="First word to read")] = 0,
    trace_id: TraceId = None,
    question_id: QuestionId = None,
    ctx: Context = None,
) -> ReadSpanOut:
    """Read a passage, at most 800 words at a time. If end_word is below total_words, call again
    with start_word set to end_word."""
    started = time.perf_counter()
    payload = passage_payload(passage_id)
    if payload is None:
        raise ToolError(f"Unknown passage_id {passage_id!r}. Use an id returned by search.")
    try:
        span = cut(payload["text"], start_word, MAX_WORDS)
    except ValueError as error:
        raise ToolError(str(error)) from error
    arguments = {"passage_id": passage_id, "start_word": start_word}
    call_id = begin_traced(trace_id, question_id, "read_span", arguments)
    if call_id:
        traces.end_call(trace_id, call_id, [passage_id])
    log_call(ctx, "read_span", arguments, [passage_id], started)
    return ReadSpanOut(
        call_id=call_id,
        passage_id=passage_id,
        citation=citation(
            payload["work_id"], passage_id, payload["page_start"], payload["page_end"]
        ),
        **span_fields(span),
    )


@server.tool(annotations=WRITES)
def write_trace(
    trace_id: Annotated[
        str | None, Field(description="Omit to open a trace; then pass the id it returns")
    ] = None,
    question: Annotated[
        str | None, Field(description="Opening only: the user's question, word for word")
    ] = None,
    types: Annotated[
        list[int] | None, Field(description="Opening only: query types of the question, 1-9")
    ] = None,
    agent: Annotated[str | None, Field(description="Opening only: model name")] = None,
    questions: Annotated[
        list[Question], Field(description="New nodes of the tree, parents first")
    ] = [],  # noqa: B006
    relations: Annotated[
        list[Relation], Field(description="Text layer: what passages state, each with its quote")
    ] = [],  # noqa: B006
    moves: Annotated[
        list[Move], Field(description="Agent layer: your moves, signed as interpretation")
    ] = [],  # noqa: B006
    stop: Annotated[Stop | None, Field(description="Close the trace; nothing can follow")] = None,
) -> TraceOut:
    """Write the trace of your reasoning on one question, one level at a time: questions of the
    tree, relations the passages state (each quote checked word for word against its passage, which
    a traced call must have returned), and your own moves. Before stop, every returned passage is
    used, in a relation or a quote, or set aside by a `sets_aside` move that says why.
    Append-only; if one item fails, nothing is stored and every problem is listed."""
    try:
        out = traces.write(trace_id, question, types, agent, questions, relations, moves, stop)
    except TraceError as error:
        raise ToolError("Nothing stored. " + " | ".join(error.problems)) from error
    return TraceOut(**out)


def warm_up() -> None:
    """Load the models without delaying the handshake, which clients time out."""
    with _engine_lock:
        get_dense_embedder()
        get_sparse_embedder()
        get_reranker()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--http", action="store_true", help="streamable HTTP instead of stdio")
    parser.add_argument("--port", type=int, default=8200)
    parser.add_argument("--log", type=Path, help="append one JSON line per tool call")
    parser.add_argument("--traces", type=Path, default=TRACES, help="where traces are stored")
    args = parser.parse_args()
    global _call_log
    _call_log = args.log
    traces.store = JsonTraceStore(args.traces)
    threading.Thread(target=warm_up, daemon=True).start()
    if args.http:
        server.run("streamable-http", port=args.port)
    else:
        server.run("stdio")


if __name__ == "__main__":
    main()
