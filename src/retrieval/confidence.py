"""Retrieval confidence tier of a chunk selection, from its single best
cross-encoder rerank score. Shown live next to the chunk rail through
`/confidence-preview` (src/api/main.py).

The highest rerank score (not the spread of scores) is the signal: it is
meaningful for a single chunk and nearly invariant to weak distractors in
the same selection. An earlier coefficient-of-variation signal was dropped
because a genuine retrieval miss (near-zero scores everywhere) inflated it.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

from src.retrieval.hybrid import RetrievedChunk
from src.retrieval.reranking import RerankedChunk

SelectedChunk = RetrievedChunk | RerankedChunk

RetrievalConfidenceTier = Literal["très faible", "faible", "moyenne", "élevée"]

# Cut points on the best rerank score in a chunk selection
# (bge-reranker-v2-m3's own score scale, not a normalized probability),
# checked against real eval/questions.yaml items, not fit as a formal sweep:
#   - Genuinely correct, gold-verified chunk sets (Q002, Q007, Q008) score
#     max ~= 0.35-0.68.
#   - A verified persistent retrieval miss (Q009's real hybrid_search+rerank
#     top-5 output — the correct gold chunk bergson_1907_EC_s4_c14 is not among them)
#     tops out at ~0.24, even at its single best candidate.
_TIER_THRESHOLDS: tuple[tuple[float, RetrievalConfidenceTier], ...] = (
    (0.28, "très faible"),
    (0.42, "faible"),
    (0.55, "moyenne"),
)


def _max_rerank_score(chunks: Sequence[SelectedChunk]) -> float | None:
    scores = [c.rerank_score for c in chunks if isinstance(c, RerankedChunk)]
    return max(scores) if scores else None


def retrieval_confidence_tier(chunks: Sequence[SelectedChunk]) -> RetrievalConfidenceTier:
    """Discrete tier from `chunks`' best rerank score. A selection with no
    rerank-scored chunk has nothing to measure and defaults to "moyenne"."""
    score = _max_rerank_score(chunks)
    if score is None:
        return "moyenne"
    for threshold, tier in _TIER_THRESHOLDS:
        if score < threshold:
            return tier
    return "élevée"
