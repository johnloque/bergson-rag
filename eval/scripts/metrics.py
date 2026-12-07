"""Rank-based retrieval metrics: recall@k and MRR.

A question counts as found when any one of its expected chunks is retrieved
(OR semantics), never only when all of them are.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

RECALL_KS = (1, 3, 5, 10)


def hit_rank(retrieved_chunk_ids: list[str], gold_chunk_ids: Iterable[str]) -> int | None:
    """1-based rank of the first retrieved chunk that is any one of
    `gold_chunk_ids`, or None if none of them appear."""
    gold_set = set(gold_chunk_ids)
    for rank, chunk_id in enumerate(retrieved_chunk_ids, start=1):
        if chunk_id in gold_set:
            return rank
    return None


def aggregate(ranks: Sequence[int | None], ks: tuple[int, ...] = RECALL_KS) -> dict[str, float]:
    """recall@k and MRR over one hit rank per question."""
    n = len(ranks)
    metrics = {f"recall@{k}": sum(r is not None and r <= k for r in ranks) / n for k in ks}
    metrics["mrr"] = sum(1 / r for r in ranks if r is not None) / n
    return metrics
