"""MCP server: `search` and `read_span` over the retrieval engine, the lexical
tools over `src/lexicon/` (dec-separate-harness-tools), and `write_trace`, the only
tool that writes (dec-trace-format). No LLM.

Usage: uv run --group mcp python -m src.mcp_server.main [--http] [--port 8200] [--log calls.jsonl]
  [--traces data/traces]
Requires Qdrant running with the built index, and the lexical index
(scripts/build_lexicon.py) for the lexical tools, and the fastText vectors
(scripts/build_vectors.py) for lexical_field. Over stdio, stdout carries the
protocol: never print to it.

--log appends one JSON line per tool call, one per query for search (spike
S11): the tool, its arguments, the passage ids returned and the time taken. Over
HTTP, an X-Run-Id request header tags each line with the run that made the call.

Given a trace_id and a question_id, search and read_span are logged in that
trace by the server itself, so the trace says which question led to which call
and the quote check knows which passages the agent was given. The lexical tools
require both, and the trace keeps what they return.
"""

from __future__ import annotations

import argparse
import json
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, TextContent, ToolAnnotations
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
from src.lexicon.cooccurrence import MAX_PARTNERS, MAX_TERMS, Cooccurrences
from src.lexicon.cooccurrence import cooccurrence as find_cooccurrence
from src.lexicon.field import MAX_WORDS as MAX_FIELD
from src.lexicon.field import Fields, LexicalField
from src.lexicon.field import lexical_field as find_field
from src.lexicon.groups import SortedUses, TermVectors
from src.lexicon.groups import sort_uses as find_groups
from src.lexicon.index import Lexicon, LexiconError
from src.lexicon.uses import MAX_LEADS, Uses
from src.lexicon.uses import uses_by_work as find_uses
from src.mcp_server.spans import Span, cut
from src.retrieval.filtering import filtered_hybrid_search
from src.retrieval.reranking import DEFAULT_RERANK_CANDIDATES, RerankedChunk, rerank
from src.trace.model import Answer, Move, Question, Relation, Stop, WordRef
from src.trace.service import MAX_CALLS, MAX_LEAD_CALLS, TraceError, TraceService
from src.trace.store import JsonTraceStore
from src.works import WORKS, resolve_paragraph_metadata

MAX_RESULTS = 10
# 4 queries of 10 passages come to about 80,000 characters, and to some 11 s of reranking.
MAX_QUERIES = 4
# Claude Code swaps an answer over some 50,000 characters for a 2 KB preview, unless the tool
# declares more (measured on 2.1.353). Four queries of ten passages of 800 words stay under this.
SEARCH_SIZE = {"anthropic/maxResultSizeChars": 250_000}
# 97% of the passages are shorter and come back whole. Picking the window closest
# to the question kept the key sentence no more often than the beginning.
MAX_WORDS = 800

CORPUS = load_corpus()

INSTRUCTIONS = (
    f"Passages from the works of {CORPUS.author}, in {CORPUS.language}. search returns whole "
    "passages, except the long ones, cut after 800 words: read the rest with read_span when you "
    "rely on them. Quote only text returned by these tools, word for word, and give the passage_id "
    f"of every quote in square brackets, e.g. [{CORPUS.example_passage_id}]. If the passages do "
    "not answer the question, say so. uses_by_work, cooccurrence and sort_uses return counts and "
    "leads, passage ids with a short extract: open a lead with read_span before you quote it or "
    "rely on it. lexical_field returns words, not passages. Judge what any tool returns: scores "
    "and counts are hints, and some of it is noise; let an unforeseen result "
    "raise the next question, and settle what it is worth after reading. To keep the record of an "
    "inquiry, open it with write_trace, wait for its answer, then pass its trace_id "
    "and the question_id each call serves to the other tools (in search, one per query); the "
    "server logs those calls. The lexical tools (uses_by_work, cooccurrence, lexical_field, "
    "sort_uses) answer only within a trace. "
    f"At most {MAX_CALLS} searches, one per query, and {MAX_LEAD_CALLS} lexical calls per trace."
)
SEARCH_DESCRIPTION = (
    f"Find the passages of {CORPUS.citation_author} most relevant to each query. Passages come "
    "query by query, best first; one that several queries find is given once, its ranks saying "
    "which. A passage over 800 words is cut to its beginning (truncated is true); read_span gives "
    "the rest. In a trace, a passage whose text an earlier call gave comes without it: text_in "
    "names that call, and read_span gives the text again if you no longer have it. Each query "
    "takes a few seconds and counts as one search."
)
TRACES = Path("data/traces")
PROCESSED = Path(__file__).resolve().parents[2] / "data" / "processed"

# One model call at a time, and no double loading between warm-up and a first call.
_engine_lock = threading.Lock()
_log_lock = threading.Lock()
_lexicon_lock = threading.Lock()
_fields_lock = threading.Lock()
_call_log: Path | None = None


server = MCPServer(CORPUS.id, instructions=INSTRUCTIONS, log_level="WARNING")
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

LexicalTraceId = Annotated[
    str, Field(description="Required: the trace opened with write_trace, which logs this call")
]
LexicalQuestionId = Annotated[
    str, Field(description="Required: the question of the tree this call serves, e.g. q0")
]
FromWords = Annotated[
    list[WordRef],
    Field(
        description="Words taken up here, as an earlier lexical call of the trace returned them, "
        "each with the id of that call. Needed when the word changes (conventionnel, then "
        "convention): the server notes by itself a word said again, plurals and the like included"
    ),
]
LookingFor = Annotated[
    str | None,
    Field(max_length=200, description="In a few words, what is looked for in the texts with this"),
]


class SpanOut(BaseModel):
    passage_id: str
    citation: str = Field(description="Reference to show next to a quote")
    text: str = Field(description="Verbatim text")
    start_word: int
    end_word: int = Field(description="Exclusive; pass it as start_word to read on")
    total_words: int
    truncated: bool = Field(description="True if the passage has more text before or after")


class SearchQuery(BaseModel):
    query: str = Field(min_length=1, description=f"Question or keywords, in {CORPUS.language}")
    question_id: QuestionId = None
    work_ids: list[str] | None = Field(
        default=None, description=f"Limit to these works: {', '.join(WORKS)}"
    )
    from_words: FromWords = []


class SearchDone(BaseModel):
    id: str = Field(description="Id of this search: its call id in the trace, if there is one")
    question_id: str | None = None
    found: int = Field(description="Number of passages found")


class PassageOut(SpanOut):
    ranks: dict[str, int] = Field(description="Its rank in each search that found it, by id")


class PassageSeen(BaseModel):
    """A passage whose text an earlier call of the trace gave."""

    passage_id: str
    citation: str
    ranks: dict[str, int]
    text_in: str = Field(description="Id of the call that gave its text; read_span gives it again")


class SearchOut(BaseModel):
    searches: list[SearchDone] = Field(description="One per query, in the order asked")
    passages: list[PassageOut | PassageSeen] = Field(
        description="Each passage once, under the first search that found it, best first"
    )


class ReadSpanOut(SpanOut):
    call_id: str | None = Field(default=None, description="Id of this call in the trace")


class UsesOut(Uses):
    call_id: str | None = Field(default=None, description="Id of this call in the trace")


class CooccurrencesOut(Cooccurrences):
    call_id: str | None = Field(default=None, description="Id of this call in the trace")


class FieldOut(LexicalField):
    call_id: str | None = Field(default=None, description="Id of this call in the trace")


class SortedUsesOut(SortedUses):
    call_id: str | None = Field(default=None, description="Id of this call in the trace")


class TraceOut(BaseModel):
    trace_id: str
    added: list[str] = Field(description="Ids stored by this call")
    calls: int = Field(description="Searches counted so far, one per query")
    calls_left: int
    open_questions: list[str] = Field(description="Questions no move has resolved or reshaped")
    unaccounted_passages: list[str] = Field(
        description="Returned passages not yet used in a relation or quote, nor set aside"
    )
    uncovered_works: list[str] = Field(
        description="Type 4: works where uses_by_work found a term, with no question of their own "
        "nor set aside"
    )
    left_out: dict[str, list[str]] = Field(
        description="Per answered question, its settled children on which its answer does not rest"
    )
    closed: bool
    answered: bool = Field(description="True once the final answer is recorded")


@cache
def _load_lexicon() -> Lexicon:
    return Lexicon.load(PROCESSED)


def get_lexicon() -> Lexicon:
    with _lexicon_lock:  # no double loading between warm-up and a first call
        return _load_lexicon()


@cache
def _load_fields() -> Fields:
    return Fields.load(get_lexicon(), PROCESSED)


def get_fields() -> Fields:
    with _fields_lock:
        return _load_fields()


def encode_tokens(contexts: list[tuple[str, int, int]]) -> np.ndarray:
    """Token vectors from the dense model that search already holds in memory."""
    with _engine_lock:
        embedder = get_dense_embedder()
        if not hasattr(embedder, "token_vectors"):
            raise LexiconError(
                "sort_uses needs the dense model in this process, and ML_SERVICE_URL sends it to a "
                "remote service that gives no token vectors: start the server without it"
            )
        return embedder.token_vectors(contexts)


term_vectors = TermVectors(encode_tokens)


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


def lemma_of(form: str) -> str | None:
    """The lemma of a form, when there is no doubt; asked only once a lexical tool has answered."""
    return get_lexicon().sure_lemmas.get(form)


traces = TraceService(JsonTraceStore(TRACES), passage_text, CORPUS.id, WORKS, lemma_of)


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


def begin_searches(
    trace_id: str | None, queries: list[SearchQuery], arguments: list[dict]
) -> list[str]:
    """Reserve one call per query, all or none; returns their ids, none without a trace."""
    if trace_id is None:
        if any(q.question_id is not None or q.from_words for q in queries):
            raise ToolError("question_id goes with a trace_id, and so does from_words")
        return []
    if any(q.question_id is None for q in queries):
        raise ToolError("in a traced search, each query names the question it serves (question_id)")
    asked = [(q.question_id, a) for q, a in zip(queries, arguments, strict=True)]
    try:
        return traces.begin_calls(trace_id, "search", asked, [q.from_words for q in queries])
    except TraceError as error:
        raise ToolError(" | ".join(error.problems)) from error


def log_call(
    ctx: Context,
    tool: str,
    arguments: dict,
    passage_ids: list[str],
    started: float,
    leads: list[str] | None = None,
    ended: float | None = None,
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
        "ms": round(((ended or time.perf_counter()) - started) * 1000),
    }
    if leads is not None:
        line["leads"] = leads
    with _log_lock, _call_log.open("a", encoding="utf-8") as log:
        log.write(json.dumps(line, ensure_ascii=False) + "\n")


def check_works(work_ids: list[str] | None) -> None:
    unknown = sorted(set(work_ids or ()) - set(WORKS))
    if unknown:
        raise ToolError(f"Unknown work_ids {unknown}. Known: {list(WORKS)}")


def lexical_call(
    ctx: Context,
    tool: str,
    arguments: dict,
    trace_id: str,
    question_id: str,
    from_words: list[WordRef],
    looking_for: str | None,
    answer: Callable[[Lexicon], BaseModel],
    leads_of: Callable[[BaseModel], list[str]],
    works_of: Callable[[BaseModel], list[str]] | None = None,
) -> dict:
    """Run a lexical tool in its trace, which keeps what it answers; its leads are logged apart from
    the passages returned whole."""
    started = time.perf_counter()
    check_works(arguments.get("work_ids"))
    try:
        call_id = traces.begin_call(trace_id, question_id, tool, arguments, from_words, looking_for)
    except TraceError as error:
        raise ToolError(" | ".join(error.problems)) from error
    returned, leads, works, result = None, None, None, None
    try:
        out = answer(get_lexicon())
        returned, leads = [], list(dict.fromkeys(leads_of(out)))
        works = works_of(out) if works_of else None
        result = out.model_dump(mode="json", exclude_defaults=True)
    except LexiconError as error:
        raise ToolError(str(error)) from error
    finally:
        traces.end_call(trace_id, call_id, returned, leads, works=works, result=result)
    log_call(ctx, tool, arguments, [], started, leads)
    return {"call_id": call_id, **out.model_dump()}


def compact(out: BaseModel) -> CallToolResult:
    """Without indentation, which makes up to 40% of a list of counts. Only fields that have a
    default are left out when empty: give none to a field whose null, zero or empty list tells
    something (g2, absent_from, truncated)."""
    return CallToolResult(
        content=[TextContent(type="text", text=out.model_dump_json(exclude_defaults=True))],
        structured_content=out.model_dump(mode="json", exclude_defaults=True),
    )


def span_fields(span: Span) -> dict:
    return {**vars(span), "truncated": span.end_word - span.start_word < span.total_words}


def citation(work_id: str, passage_id: str, page_start: dict, page_end: dict) -> str:
    meta = resolve_paragraph_metadata(work_id, passage_id)
    first, last = page_start["display"], page_end["display"]
    pages = f"p. {first}" if first == last else f"p. {first}-{last}"
    text = f"« {meta.text_title} » ({meta.text_year}), " if meta.text_title else ""
    work = f"{meta.work_title} ({meta.work_year})"
    return f"{CORPUS.citation_author}, {text}{work}, {pages} [{passage_id}]"


def ranking(query: str, k: int, work_ids: list[str] | None) -> list[RerankedChunk]:
    with _engine_lock:
        candidates = filtered_hybrid_search(
            get_qdrant_client(),
            query,
            dense_embedder=get_dense_embedder(),
            sparse_embedder=get_sparse_embedder(),
            limit=DEFAULT_RERANK_CANDIDATES,
            work_ids=work_ids or None,
        )
        return rerank(query, candidates, get_reranker())[:k]


@server.tool(annotations=READ_ONLY, meta=SEARCH_SIZE, description=SEARCH_DESCRIPTION)
def search(
    queries: Annotated[
        list[SearchQuery],
        Field(
            min_length=1,
            max_length=MAX_QUERIES,
            description="Independent searches, each ranked on its own",
        ),
    ],
    k: Annotated[int, Field(ge=1, le=MAX_RESULTS, description="Passages per query")] = 5,
    trace_id: TraceId = None,
    ctx: Context = None,
) -> Annotated[CallToolResult, SearchOut]:
    check_works([work for q in queries for work in q.work_ids or ()])
    arguments = [{"query": q.query, "k": k, "work_ids": q.work_ids} for q in queries]
    call_ids = begin_searches(trace_id, queries, arguments)
    labels = call_ids or [f"s{number}" for number in range(1, len(queries) + 1)]
    ranked, times = [], []
    try:
        for q in queries:
            started = time.perf_counter()
            ranked.append(ranking(q.query, k, q.work_ids))
            times.append((started, time.perf_counter()))
    finally:
        # One failure and the agent gets nothing: then no search of the call counts.
        done = len(times) == len(queries)
        for i, call_id in enumerate(call_ids):
            ids = [c.paragraph_ids[0] for c in ranked[i]] if done else None
            ms = round((times[i][1] - times[i][0]) * 1000) if done else None
            traces.end_call(trace_id, call_id, ids, ms=ms)
    given = traces.texts_given(trace_id, before=call_ids[0]) if call_ids else {}
    passages: dict[str, PassageOut | PassageSeen] = {}
    for label, chunks, asked, (started, ended) in zip(
        labels, ranked, arguments, times, strict=True
    ):
        log_call(ctx, "search", asked, [c.paragraph_ids[0] for c in chunks], started, ended=ended)
        for rank, c in enumerate(chunks, 1):
            passage_id = c.paragraph_ids[0]
            if passage_id not in passages:
                known = {
                    "passage_id": passage_id,
                    "citation": citation(c.work_id, passage_id, c.page_start, c.page_end),
                    "ranks": {},
                }
                if passage_id in given:
                    passages[passage_id] = PassageSeen(**known, text_in=given[passage_id])
                else:
                    span = span_fields(cut(c.text, 0, MAX_WORDS))
                    passages[passage_id] = PassageOut(**known, **span)
            passages[passage_id].ranks.setdefault(label, rank)
    searches = [
        SearchDone(id=label, question_id=q.question_id, found=len(chunks))
        for label, q, chunks in zip(labels, queries, ranked, strict=True)
    ]
    return compact(SearchOut(searches=searches, passages=list(passages.values())))


@server.tool(annotations=READ_ONLY)
def read_span(
    passage_id: Annotated[
        str, Field(description=f"As returned by search, e.g. {CORPUS.example_passage_id}")
    ],
    start_word: Annotated[int, Field(ge=0, description="First word to read")] = 0,
    trace_id: TraceId = None,
    question_id: QuestionId = None,
    ctx: Context = None,
) -> Annotated[CallToolResult, ReadSpanOut]:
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
    reference = citation(payload["work_id"], passage_id, payload["page_start"], payload["page_end"])
    return compact(
        ReadSpanOut(call_id=call_id, passage_id=passage_id, citation=reference, **span_fields(span))
    )


@server.tool(annotations=READ_ONLY)
def uses_by_work(
    term: Annotated[
        str,
        Field(min_length=1, description="A word, or an expression such as « élan vital »"),
    ],
    trace_id: LexicalTraceId,
    question_id: LexicalQuestionId,
    work_ids: Annotated[
        list[str] | None, Field(description=f"Limit to these works: {', '.join(WORKS)}")
    ] = None,
    family: Annotated[
        bool,
        Field(
            description="Count a word with its family, virtualité with virtuel; never for an "
            "expression"
        ),
    ] = True,
    leads_per_work: Annotated[
        int, Field(ge=0, le=MAX_LEADS, description=f"Passages shown, {MAX_LEADS} at most in all")
    ] = 2,
    from_words: FromWords = [],  # noqa: B006
    looking_for: LookingFor = None,
    ctx: Context = None,
) -> Annotated[CallToolResult, UsesOut]:
    """In which works does the author use this term? Occurrences and rate per 10,000 words in each
    work of the corpus, the forms counted, and leads: passages to open with read_span before
    quoting. To see more passages of one work, name it in work_ids and raise leads_per_work."""
    arguments = {
        "term": term,
        "work_ids": work_ids,
        "family": family,
        "leads_per_work": leads_per_work,
    }
    out = lexical_call(
        ctx, "uses_by_work", arguments, trace_id, question_id, from_words, looking_for,
        lambda lexicon: find_uses(lexicon, **arguments),
        lambda uses: [lead.passage_id for w in uses.works for lead in w.leads],
        lambda uses: [w.work_id for w in uses.works if w.occurrences],
    )  # fmt: skip
    return compact(UsesOut(**out))


@server.tool(annotations=READ_ONLY)
def cooccurrence(
    terms: Annotated[
        list[str],
        Field(
            min_length=1,
            max_length=MAX_TERMS,
            description="One term for its partners, several for every pair; a word, or an "
            "expression such as « élan vital »",
        ),
    ],
    trace_id: LexicalTraceId,
    question_id: LexicalQuestionId,
    work_ids: Annotated[
        list[str] | None,
        Field(description=f"Count in these works only: {', '.join(WORKS)}"),
    ] = None,
    limit: Annotated[
        int, Field(ge=1, le=MAX_PARTNERS, description="Partners shown, for one term")
    ] = 10,
    from_words: FromWords = [],  # noqa: B006
    looking_for: LookingFor = None,
    ctx: Context = None,
) -> Annotated[CallToolResult, CooccurrencesOut]:
    """With which words is this term significantly associated, and in which works? Counted by
    sentence: shared sentences, those chance would give, and G2, over the works searched and again
    within each work. A link strong over the corpus and weak within a work only says that both words
    belong to that work's subject. Terms asked for are counted with their family (virtualité with
    virtuel), partners are not. Leads are to open with read_span before quoting."""
    arguments = {"terms": terms, "work_ids": work_ids, "limit": limit}
    out = lexical_call(
        ctx, "cooccurrence", arguments, trace_id, question_id, from_words, looking_for,
        lambda lexicon: find_cooccurrence(lexicon, **arguments),
        lambda found: [p.lead.passage_id for p in found.partners]
        + [lead.passage_id for p in found.pairs for lead in p.leads],
    )  # fmt: skip
    return compact(CooccurrencesOut(**out))


@server.tool(annotations=READ_ONLY)
def lexical_field(
    terms: Annotated[
        list[str],
        Field(
            min_length=1,
            max_length=MAX_TERMS,
            description="A word, or an expression such as « élan vital »; several are taken "
            "together, as one notion said in several words",
        ),
    ],
    trace_id: LexicalTraceId,
    question_id: LexicalQuestionId,
    mode: Annotated[
        Literal["term", "concept"],
        Field(description="term: words akin to it. concept: fields that form around it"),
    ] = "term",
    limit: Annotated[int, Field(ge=1, le=MAX_FIELD, description="Words shown")] = 20,
    from_words: FromWords = [],  # noqa: B006
    looking_for: LookingFor = None,
    ctx: Context = None,
) -> Annotated[CallToolResult, FieldOut]:
    """Which words of the corpus go with this term? Two questions.
    mode="term": the words nearest to it in general French, even when the author never uses it.
    Similarity is not the author's sense: it brings in modern or everyday neighbours and antonyms,
    and marks no natural cut. Keep the few that say the notion.
    mode="concept": the words its passages hold more often than the other passages of the same
    works, grouped by kinship. Compare inside with expected, and look at passages: a word found in
    one or two may owe its place to a single page. A word that stands out is near the concept, which
    says nothing of their relation.
    Totals help to prune: a word found everywhere tells little. Nothing is given by work
    (uses_by_work) and no passage is returned: a surprising word is a question to put to
    cooccurrence, search and reading. Empty fields are left out."""
    arguments = {"terms": terms, "mode": mode, "limit": limit}
    out = lexical_call(
        ctx, "lexical_field", arguments, trace_id, question_id, from_words, looking_for,
        lambda _: find_field(get_fields(), **arguments),
        lambda _: [],
    )  # fmt: skip
    return compact(FieldOut(**out))


@server.tool(annotations=READ_ONLY)
def sort_uses(
    term: Annotated[
        str,
        Field(min_length=1, description="A word, or an expression such as « élan vital »"),
    ],
    trace_id: LexicalTraceId,
    question_id: LexicalQuestionId,
    work_ids: Annotated[
        list[str] | None, Field(description=f"Limit to these works: {', '.join(WORKS)}")
    ] = None,
    correct_form: Annotated[
        bool,
        Field(
            description="Take out what each form (singular, plural, feminine) has of its own, when "
            "groups follow the form"
        ),
    ] = False,
    family: Annotated[
        bool,
        Field(
            description="Add the family, virtualité to virtuel; groups then often follow the lemma"
        ),
    ] = False,
    from_words: FromWords = [],  # noqa: B006
    looking_for: LookingFor = None,
    ctx: Context = None,
) -> Annotated[CallToolResult, SortedUsesOut]:
    """What are the different types of use of this term? Its occurrences, grouped by the likeness of
    their contexts. The groups have no name: name them from their contexts, or say that they are
    none. A group may follow the number, the work, a set phrase or one page's subject rather than a
    sense: compare its forms and works with those of the whole, see whether the drawn contexts fit
    the name the central ones suggest, and ask again with correct_form. The silhouette is a hint, to
    read against silhouette_without_groups: a cut under it may still read well, one over it may mean
    nothing. No clear groups is a result too: one use throughout, or uses that shade into one
    another. Contexts are leads, to open with read_span before quoting. Up to half a minute for a
    frequent word; asking again at once for the same term and works is quick. Empty fields are left
    out."""
    arguments = {
        "term": term,
        "work_ids": work_ids,
        "correct_form": correct_form,
        "family": family,
    }
    out = lexical_call(
        ctx, "sort_uses", arguments, trace_id, question_id, from_words, looking_for,
        lambda lexicon: find_groups(lexicon, term_vectors, **arguments),
        lambda found: [c.passage_id for g in found.groups for c in (*g.central, *g.drawn)]
        + [c.passage_id for c in found.contexts],
    )  # fmt: skip
    return compact(SortedUsesOut(**out))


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
        list[Move], Field(description="Interpretation layer: findings drawn from the passages")
    ] = [],  # noqa: B006
    stop: Annotated[
        Stop | None, Field(description="Close the trace; only the answer can follow")
    ] = None,
    hypothesis: Annotated[
        str | None,
        Field(
            min_length=1,
            description="Opening only: a claim on what the texts answer, and what would refute it",
        ),
    ] = None,
    answer: Annotated[
        Answer | None,
        Field(description="Once, alone, after stop: the page the user is about to read"),
    ] = None,
) -> Annotated[CallToolResult, TraceOut]:
    """Write the record of an inquiry into one question, one level at a time: questions of the
    tree, relations the passages state (each quote checked word for word against its passage, which
    a traced call must have returned), and the findings drawn from them. Each question carries a
    hypothesis about the texts, written before any call for it; an `astonishment` move states what
    the passages make of it (`verdicts`) and what in them is astonishing in its light, on
    which `raises` and `reshapes` may rest. Each new question comes with one `raises` move of the
    same call that `creates` it and rests on the one thing it starts from, older than it: a passage
    (quote or relation), a result of a lexical tool, or an earlier move. Before stop,
    every returned passage is used, in a relation or a quote, or set aside by a `sets_aside`
    move that says why, a few
    passages at a time; in a tree with a type 4 question, every work where uses_by_work found a
    term has a question of its own (`work`) or is set aside too. A natural stop also needs every
    question answered or reshaped, a verdict on the hypothesis of each question answered, and a
    passage read in each work a question answers for. After stop, one last call records the
    `answer`: its quotes are checked, each against the passages the page cites.
    Append-only; if one item fails, nothing is stored and every problem is listed."""
    try:
        out = traces.write(
            trace_id,
            question,
            types,
            agent,
            questions,
            relations,
            moves,
            stop,
            hypothesis,
            answer,
        )
    except TraceError as error:
        raise ToolError("Nothing stored. " + " | ".join(error.problems)) from error
    return compact(TraceOut(**out))


def warm_up() -> None:
    """Load the models without delaying the handshake, which clients time out."""
    try:
        get_lexicon()
        _ = get_fields().candidates, get_fields().expression_rows
    except LexiconError:
        pass  # each lexical call says what is missing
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
