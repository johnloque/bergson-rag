"""Unit tests for eval/scripts/metrics.py — pure functions, no Qdrant or
question set required."""

from __future__ import annotations

import pytest

from eval.scripts.metrics import aggregate, hit_rank


def test_hit_rank_returns_first_matching_position():
    assert hit_rank(["x", "y", "a_c1", "z"], ("a_c1",)) == 3


def test_hit_rank_none_when_no_match():
    assert hit_rank(["x", "y"], ("a_c1",)) is None


def test_hit_rank_multi_ground_truth_is_or_not_and():
    """Only one of several chunk_ids needs to appear — never both."""
    assert hit_rank(["x", "b_c2"], ("b_c1", "b_c2")) == 2
    assert hit_rank(["b_c1", "x"], ("b_c1", "b_c2")) == 1


def test_aggregate_recall_and_mrr():
    metrics = aggregate([1, 4, None])

    assert metrics["recall@1"] == pytest.approx(1 / 3)
    assert metrics["recall@3"] == pytest.approx(1 / 3)
    assert metrics["recall@5"] == pytest.approx(2 / 3)
    assert metrics["mrr"] == pytest.approx((1 + 1 / 4) / 3)
