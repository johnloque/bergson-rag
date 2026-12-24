"""Read-only routes over the traces of the agent's inquiries (`src/trace/`): the list, one trace
with what its display needs, and one passage of it with its quotes located. No LLM, no model loaded,
and nothing written: the MCP server is the only one to write a trace (dec-trace-format).
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from qdrant_client import QdrantClient, models
from qdrant_client.http.exceptions import ApiException

from src.api.dependencies import COLLECTION_NAME, get_qdrant_client
from src.api.lexicon import load_lexicon
from src.api.schemas import (
    PassageMark,
    TraceHeading,
    TraceListResponse,
    TracePassage,
    TracePassageText,
    TraceResponse,
)
from src.ids import parse_passage_id
from src.lexicon.index import LexiconError
from src.trace import view
from src.trace.store import JsonTraceStore
from src.works import WORKS, resolve_paragraph_metadata

log = logging.getLogger(__name__)
router = APIRouter(prefix="/traces", tags=["traces"])

TRACES = Path(os.environ.get("BERGSON_TRACES", "data/traces"))


def get_trace_store() -> JsonTraceStore:
    return JsonTraceStore(TRACES)


def get_lemma_of() -> view.LemmaOf:
    """Without a lexical index, only words said in the same form are linked."""
    try:
        return load_lexicon().sure_lemmas.get
    except (LexiconError, OSError) as error:
        log.warning("no lexical index, inflected forms are not linked: %s", error)
        return lambda _: None


def _load(store: JsonTraceStore, trace_id: str) -> dict:
    try:
        return store.load(trace_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=f"trace {trace_id} not found") from error


def _payloads(client: QdrantClient, passages: list[str]) -> dict[str, dict]:
    if not passages:
        return {}
    points, _ = client.scroll(
        COLLECTION_NAME,
        scroll_filter=models.Filter(
            must=[models.FieldCondition(key="paragraph_ids", match=models.MatchAny(any=passages))]
        ),
        limit=len(passages),
        with_payload=["paragraph_ids", "page_start", "page_end", "text"],
    )
    return {p: point.payload for point in points for p in point.payload["paragraph_ids"]}


def _passage(passage: str, payload: dict | None) -> TracePassage:
    work_id = parse_passage_id(passage).work_id
    meta = resolve_paragraph_metadata(work_id, passage)
    pages = None
    if payload:
        first, last = payload["page_start"]["display"], payload["page_end"]["display"]
        pages = first if first == last else f"{first}-{last}"
    return TracePassage(
        work_id=work_id,
        work_title=meta.work_title,
        work_year=meta.work_year,
        text_title=meta.text_title,
        text_year=meta.text_year,
        pages=pages,
    )


@router.get("", response_model=TraceListResponse)
def list_traces(store: JsonTraceStore = Depends(get_trace_store)) -> TraceListResponse:
    """Newest first. A file that is not a readable trace is left out, and logged."""
    headings = []
    for trace_id in store.ids():
        try:
            headings.append(TraceHeading(**view.heading(store.load(trace_id))))
        except (json.JSONDecodeError, KeyError) as error:
            log.warning("trace %s left out of the list: %r", trace_id, error)
    return TraceListResponse(traces=sorted(headings, key=lambda t: t.created, reverse=True))


@router.get("/{trace_id}", response_model=TraceResponse)
def get_trace(
    trace_id: str,
    store: JsonTraceStore = Depends(get_trace_store),
    lemma_of: view.LemmaOf = Depends(get_lemma_of),
    client: QdrantClient = Depends(get_qdrant_client),
) -> TraceResponse:
    """The trace as stored and, apart, what is computed for its display. Without the index of the
    passages the inquiry is still served, with no page numbers (`passages_available` false)."""
    trace = _load(store, trace_id)
    passages = view.passage_ids(trace)
    try:
        payloads, available = _payloads(client, passages), True
    except ApiException as error:
        log.warning("passages of trace %s not served: %r", trace_id, error)
        payloads, available = {}, False
    return TraceResponse(
        trace=trace,
        computed=view.computed(trace, lemma_of),
        passages={p: _passage(p, payloads.get(p)) for p in passages},
        works={work_id: work.title for work_id, work in WORKS.items()},
        passages_available=available,
    )


@router.get("/{trace_id}/passages/{passage_id}", response_model=TracePassageText)
def get_trace_passage(
    trace_id: str,
    passage_id: str,
    store: JsonTraceStore = Depends(get_trace_store),
    client: QdrantClient = Depends(get_qdrant_client),
) -> TracePassageText:
    """The whole text of a passage the trace met, with the places of its quotes."""
    trace = _load(store, trace_id)
    if passage_id not in view.passage_ids(trace):
        raise HTTPException(status_code=404, detail=f"{passage_id} is not in trace {trace_id}")
    try:
        payload = _payloads(client, [passage_id]).get(passage_id)
    except ApiException as error:
        raise HTTPException(status_code=503, detail="the passages are not reachable") from error
    if payload is None:
        raise HTTPException(status_code=404, detail=f"{passage_id} is no longer in the index")
    text = payload["text"]
    return TracePassageText(
        passage_id=passage_id,
        text=text,
        marks=[PassageMark(**mark) for mark in view.marks(trace, passage_id, text)],
    )
