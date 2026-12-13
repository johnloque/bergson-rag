"""Corpus-prefixed, section-scoped ids for sections, passages and chunks.

    section   bergson_1907_EC_s12
    passage   bergson_1907_EC_s12_p3   3rd paragraph of section 12
    chunk     bergson_1907_EC_s12_c3   3rd chunk of section 12

The corpus id comes first so that no id assumes a single corpus. Numbering
restarts in each section, so an inserted or removed paragraph only shifts the
ids of its own section; `content_sha` and `data/id_history.csv` track the
shifts that remain (see `scripts/build_id_history.py`).

A work id may itself contain underscores (``1934_PM``), so parsing anchors on
the corpus prefix and the trailing ``_s<n>`` / ``_p<n>`` / ``_c<n>`` parts.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

CORPUS_ID = "bergson"

_UNIT_PATTERN = re.compile(
    r"^(?P<corpus>[a-z0-9]+)_(?P<work>.+)_s(?P<section>\d+)_(?P<kind>[pc])(?P<number>\d+)$"
)
_SECTION_PATTERN = re.compile(r"^(?P<corpus>[a-z0-9]+)_(?P<work>.+)_s(?P<section>\d+)$")

# Finds passage ids inside free text (agent answers, citations in brackets).
PASSAGE_ID_IN_TEXT = re.compile(r"[a-z0-9]+_\d{4}_[0-9A-Za-z]+_s\d+_p\d+")


@dataclass(frozen=True)
class UnitId:
    corpus_id: str
    work_id: str
    section: int
    number: int


def section_id(work_id: str, section: int, corpus_id: str = CORPUS_ID) -> str:
    return f"{corpus_id}_{work_id}_s{section}"


def passage_id(work_id: str, section: int, paragraph: int, corpus_id: str = CORPUS_ID) -> str:
    return f"{section_id(work_id, section, corpus_id)}_p{paragraph}"


def chunk_id(work_id: str, section: int, chunk: int, corpus_id: str = CORPUS_ID) -> str:
    return f"{section_id(work_id, section, corpus_id)}_c{chunk}"


def _parse_unit(value: str, kind: str, name: str) -> UnitId:
    match = _UNIT_PATTERN.match(value)
    if match is None or match.group("kind") != kind:
        raise ValueError(f"not a {name} (expected '<corpus>_<work>_s<n>_{kind}<n>'): {value!r}")
    return UnitId(
        match.group("corpus"),
        match.group("work"),
        int(match.group("section")),
        int(match.group("number")),
    )


def parse_passage_id(value: str) -> UnitId:
    """'bergson_1934_PM_s3_p2' -> UnitId('bergson', '1934_PM', 3, 2)."""
    return _parse_unit(value, "p", "passage_id")


def parse_chunk_id(value: str) -> UnitId:
    return _parse_unit(value, "c", "chunk_id")


def parse_section_id(value: str) -> tuple[str, str, int]:
    match = _SECTION_PATTERN.match(value)
    if match is None:
        raise ValueError(f"not a section_id (expected '<corpus>_<work>_s<n>'): {value!r}")
    return match.group("corpus"), match.group("work"), int(match.group("section"))


def content_sha(text: str) -> str:
    """First 16 hex digits of the SHA-256 of a passage's cleaned text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
