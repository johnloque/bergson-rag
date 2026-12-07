"""Toy MCP server for spike S5: `search` and `read_span` over the existing
retrieval engine. Read-only, no LLM, nothing persisted.

Usage: uv run --group mcp python -m src.mcp_server.main [--http] [--port 8200]
Requires Qdrant running with the built index. Over stdio, stdout carries the
protocol: never print to it.
"""

from __future__ import annotations

import argparse
import threading
from typing import Annotated

from mcp.server import MCPServer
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
from src.mcp_server.spans import Span, cut
from src.retrieval.filtering import filtered_hybrid_search
from src.retrieval.reranking import DEFAULT_RERANK_CANDIDATES, rerank
from src.works import WORKS, resolve_paragraph_metadata

MAX_RESULTS = 10
# 97% of the passages are shorter and come back whole. Picking the window closest
# to the question kept the key sentence no more often than the beginning.
MAX_WORDS = 800

INSTRUCTIONS = (
    "Passages from the works of Henri Bergson, in French. search returns whole passages, except "
    "the long ones, cut after 800 words: read the rest with read_span when you rely on them. Quote "
    "only text returned by these tools, word for word, and give the passage_id of every quote in "
    "square brackets, e.g. [1907_EC_p25]. If the passages do not answer the question, say so."
)

# One model call at a time, and no double loading between warm-up and a first call.
_engine_lock = threading.Lock()

server = MCPServer("bergson", instructions=INSTRUCTIONS, log_level="WARNING")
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
) -> SearchOut:
    """Find the passages of Bergson most relevant to a question. A passage over 800 words is cut to
    its beginning (truncated is true); read_span gives the rest."""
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
    passage_id: Annotated[str, Field(description="As returned by search, e.g. 1907_EC_p25")],
    start_word: Annotated[int, Field(ge=0, description="First word to read")] = 0,
) -> SpanOut:
    """Read a passage, at most 800 words at a time. If end_word is below total_words, call again
    with start_word set to end_word."""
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
    args = parser.parse_args()
    threading.Thread(target=warm_up, daemon=True).start()
    if args.http:
        server.run("streamable-http", port=args.port)
    else:
        server.run("stdio")


if __name__ == "__main__":
    main()
