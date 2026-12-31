"""Per-corpus configuration, read from ``src/corpora/<id>.toml``.

Holds what changes from one corpus to another and is not the corpus text itself. For now: the
author and language named in the MCP texts, and the citation format. The other corpus-specific
settings (stemmer, lexical vectors, segmentation, retrieval parameters) are still in code.

The corpus is the one of ``src.ids.CORPUS_ID``. There is no switch between corpora yet: the Qdrant
collection, the work table (``src/works.py``) and the ingestion are still Bergson's only.
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from src.ids import CORPUS_ID

CORPORA_DIR = Path(__file__).resolve().parent / "corpora"
# What the ingestion and the lexical index leave; an installation has its own (bergson.py)
PROCESSED = Path(
    os.environ.get("BERGSON_PROCESSED")
    or Path(__file__).resolve().parents[1] / "data" / "processed"
)


@dataclass(frozen=True)
class CorpusConfig:
    id: str
    author: str
    citation_author: str
    language: str
    example_passage_id: str


@cache
def load_corpus(corpus_id: str = CORPUS_ID) -> CorpusConfig:
    path = CORPORA_DIR / f"{corpus_id}.toml"
    if not path.is_file():
        known = sorted(p.stem for p in CORPORA_DIR.glob("*.toml"))
        raise ValueError(f"unknown corpus {corpus_id!r}; known: {known}")
    with path.open("rb") as f:
        config = CorpusConfig(**tomllib.load(f))
    if config.id != corpus_id:
        raise ValueError(f"{path.name} declares id {config.id!r}")
    if not config.example_passage_id.startswith(f"{corpus_id}_"):
        raise ValueError(f"{path.name}: example_passage_id lacks the prefix {corpus_id}_")
    return config
