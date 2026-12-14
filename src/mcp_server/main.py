"""Toy MCP server for spike S5: `search` and `read_span` over the existing
retrieval engine. Read-only, no LLM, nothing persisted.

Usage: uv run --group mcp python -m src.mcp_server.main [--http] [--port 8200] [--log calls.jsonl]
Requires Qdrant running with the built index. Over stdio, stdout carries the
protocol: never print to it.

--log appends one JSON line per tool call (spike S11): the tool, its arguments,
the passage ids returned and the time taken. Over HTTP, an X-Run-Id request
header tags each line with the run that made the call.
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
from src.corpus import load_corpus
from src.mcp_server.spans import Span, cut
from src.retrieval.filtering import filtered_hybrid_search
from src.retrieval.reranking import DEFAULT_RERANK_CANDIDATES, rerank
from src.works import WORKS, resolve_paragraph_metadata

MAX_RESULTS = 10
# 97% of the passages are shorter and come back whole. Picking the window closest
# to the question kept the key sentence no more often than the beginning.
MAX_WORDS = 800

CORPUS = load_corpus()

INSTRUCTIONS = (
    f"Passages from the works of {CORPUS.author}, in {CORPUS.language}. search returns whole "
    "passages, except the long ones, cut after 800 words: read the rest with read_span when you "
    "rely on them. Quote only text returned by these tools, word for word, and give the passage_id "
    f"of every quote in square brackets, e.g. [{CORPUS.example_passage_id}]. If the passages do "
    "not answer the question, say so."
)
SEARCH_DESCRIPTION = (
    f"Find the passages of {CORPUS.citation_author} most relevant to a question. A passage over "
    "800 words is cut to its beginning (truncated is true); read_span gives the rest."
)

# One model call at a time, and no double loading between warm-up and a first call.
_engine_lock = threading.Lock()
_log_lock = threading.Lock()
_call_log: Path | None = None


server = MCPServer(CORPUS.id, instructions=INSTRUCTIONS, log_level="WARNING")
READ_ONLY = ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False)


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
        "corpus_id": CORPUS.id,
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
    work = f"{meta.work_title} ({meta.work_year})"
    return f"{CORPUS.citation_author}, {text}{work}, {pages} [{passage_id}]"


@server.tool(annotations=READ_ONLY, description=SEARCH_DESCRIPTION)
def search(
    query: Annotated[
        str, Field(min_length=1, description=f"Question or keywords, in {CORPUS.language}")
    ],
    k: Annotated[int, Field(ge=1, le=MAX_RESULTS, description="Number of passages")] = 5,
    work_ids: Annotated[
        list[str] | None, Field(description=f"Limit to these works: {', '.join(WORKS)}")
    ] = None,
    ctx: Context = None,
) -> SearchOut:
    started = time.perf_counter()
    unknown = sorted(set(work_ids or ()) - set(WORKS))
    if unknown:
        raise ToolError(f"Unknown work_ids {unknown}. Known: {list(WORKS)}")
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
    log_call(ctx, "search", {"query": query, "k": k, "work_ids": work_ids}, passage_ids, started)
    return SearchOut(
        results=[
            SpanOut(
                passage_id=c.paragraph_ids[0],
                citation=citation(c.work_id, c.paragraph_ids[0], c.page_start, c.page_end),
                **span_fields(cut(c.text, 0, MAX_WORDS)),
            )
            for c in ranked
        ]
    )


@server.tool(annotations=READ_ONLY)
def read_span(
    passage_id: Annotated[
        str, Field(description=f"As returned by search, e.g. {CORPUS.example_passage_id}")
    ],
    start_word: Annotated[int, Field(ge=0, description="First word to read")] = 0,
    ctx: Context = None,
) -> SpanOut:
    """Read a passage, at most 800 words at a time. If end_word is below total_words, call again
    with start_word set to end_word."""
    started = time.perf_counter()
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
    if not points:
        raise ToolError(f"Unknown passage_id {passage_id!r}. Use an id returned by search.")
    payload = points[0].payload
    try:
        span = cut(payload["text"], start_word, MAX_WORDS)
    except ValueError as error:
        raise ToolError(str(error)) from error
    arguments = {"passage_id": passage_id, "start_word": start_word}
    log_call(ctx, "read_span", arguments, [passage_id], started)
    return SpanOut(
        passage_id=passage_id,
        citation=citation(
            payload["work_id"], passage_id, payload["page_start"], payload["page_end"]
        ),
        **span_fields(span),
    )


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
    args = parser.parse_args()
    global _call_log
    _call_log = args.log
    threading.Thread(target=warm_up, daemon=True).start()
    if args.http:
        server.run("streamable-http", port=args.port)
    else:
        server.run("stdio")


if __name__ == "__main__":
    main()
