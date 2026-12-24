"""Lexical analyses of a term, computed when the reader of an inquiry asks for them. The counts are
those of the MCP tools (`src/lexicon/`), with the same defaults: no LLM, no model loaded. Nothing is
written, in the trace least of all: the agent never saw them.
"""

from __future__ import annotations

import threading
from functools import cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.schemas import LexicalAnalysis
from src.lexicon.field import Fields, lexical_field
from src.lexicon.index import Lexicon, LexiconError
from src.lexicon.uses import uses_by_work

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


@router.get("/{analysis}", response_model=LexicalAnalysis)
def analyse(
    analysis: Literal["specificities", "neighbours", "uses"],
    term: Annotated[str, Query(min_length=1, max_length=100)],
    fields: Fields = Depends(get_fields),
) -> LexicalAnalysis:
    """One analysis of one term over the whole corpus, in the shape of a traced call."""
    try:
        if analysis == "uses":
            tool, arguments = "uses_by_work", {"term": term}
            result = uses_by_work(fields.lexicon, term)
        else:
            mode = "concept" if analysis == "specificities" else "term"
            tool, arguments = "lexical_field", {"terms": [term], "mode": mode}
            result = lexical_field(fields, [term], mode)
    except LexiconError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return LexicalAnalysis(
        tool=tool, arguments=arguments, result=result.model_dump(mode="json", exclude_defaults=True)
    )
