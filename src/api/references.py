"""The reference of a passage, in parts: a display writes the work, the year, the page and the
paragraph from it (rule-form-of-a-passage-reference)."""

from __future__ import annotations

from qdrant_client import QdrantClient, models

from src.api.schemas import TracePassage
from src.ids import parse_passage_id
from src.indexing.qdrant_index import COLLECTION_NAME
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


def payloads_of(client: QdrantClient, passages: list[str]) -> dict[str, dict]:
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


def reference_of(passage: str, payload: dict | None) -> TracePassage:
    """The reference of a passage from its payload in the index, if it was found there."""
    pages = None
    if payload:
        first, last = payload["page_start"]["display"], payload["page_end"]["display"]
        pages = first if first == last else f"{first}-{last}"
    return reference(passage, pages)
