"""Lexical analyses of a term, computed when the reader of an inquiry asks for them. The counts are
those of the MCP tools (`src/lexicon/`), with the same defaults: no LLM, no model loaded. Nothing is
written, in the trace least of all: the agent never saw them.
"""

from __future__ import annotations

import logging
import threading
from functools import cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import ApiException

from src.api.dependencies import get_qdrant_client
from src.api.references import payloads_of, reference_of
from src.api.schemas import LexicalAnalysis, TracePassage
from src.lexicon.cooccurrence import cooccurrence
from src.lexicon.field import Fields, lexical_field
from src.lexicon.index import Lexicon, LexiconError
from src.lexicon.uses import uses_by_work

log = logging.getLogger(__name__)
router = APIRouter(prefix="/lexicon", tags=["lexicon"])
PROCESSED = Path(__file__).resolve().parents[2] / "data" / "processed"
_lock = threading.RLock()  # two requests at once must not load the index twice


@cache
def _lexicon() -> Lexicon:
    return Lexicon.load(PROCESSED)


@cache
def _fields() -> Fields:
    return Fields.load(_lexicon(), PROCESSED)


def load_lexicon() -> Lexicon:
    with _lock:
        return _lexicon()


def get_fields() -> Fields:
    try:
        with _lock:
            return _fields()
    except (LexiconError, OSError) as error:
        raise HTTPException(status_code=503, detail="the lexical index is not built") from error


def _references(client: QdrantClient, passages: list[str]) -> dict[str, TracePassage]:
    """Without the index of the passages, the references have no page."""
    try:
        payloads = payloads_of(client, passages)
    except ApiException as error:
        log.warning("pages of the leads not served: %r", error)
        payloads = {}
    return {p: reference_of(p, payloads.get(p)) for p in passages}


@router.get("/{analysis}", response_model=LexicalAnalysis)
def analyse(
    analysis: Literal["specificities", "neighbours", "uses", "associations"],
    term: Annotated[str, Query(min_length=1, max_length=100)],
    fields: Fields = Depends(get_fields),
    client: QdrantClient = Depends(get_qdrant_client),
) -> LexicalAnalysis:
    """One analysis of one term over the whole corpus, in the shape of a traced call."""
    leads: list[str] = []
    try:
        if analysis == "uses":
            tool, arguments = "uses_by_work", {"term": term}
            result = uses_by_work(fields.lexicon, term)
        elif analysis == "associations":
            tool, arguments = "cooccurrence", {"terms": [term]}
            result = cooccurrence(fields.lexicon, [term])
            leads = list(dict.fromkeys(p.lead.passage_id for p in result.partners))
        else:
            mode = "concept" if analysis == "specificities" else "term"
            tool, arguments = "lexical_field", {"terms": [term], "mode": mode}
            result = lexical_field(fields, [term], mode)
    except LexiconError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return LexicalAnalysis(
        tool=tool,
        arguments=arguments,
        result=result.model_dump(mode="json", exclude_defaults=True),
        passages=_references(client, leads),
    )
