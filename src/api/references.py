"""The reference of a passage, in parts: a display writes the work, the year, the page and the
paragraph from it (rule-form-of-a-passage-reference)."""

from __future__ import annotations

from src.api.schemas import TracePassage
from src.ids import parse_passage_id
from src.works import resolve_paragraph_metadata


def reference(passage: str, pages: str | None) -> TracePassage:
    """`pages` as the index displays them, null when it does not give them."""
    work_id = parse_passage_id(passage).work_id
    meta = resolve_paragraph_metadata(work_id, passage)
    return TracePassage(
        work_id=work_id,
        work_title=meta.work_title,
        work_year=meta.work_year,
        text_title=meta.text_title,
        text_year=meta.text_year,
        pages=pages,
    )
