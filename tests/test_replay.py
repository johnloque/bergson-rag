"""Unit tests for the retrieval replay (eval/scripts/run_replay.py, stats.py,
replay_store.py): no model, Qdrant or data/processed needed."""

from __future__ import annotations

import json
import socket
import sqlite3

import pytest

from eval.scripts.metrics import GoldItem, aggregate, score_item
from eval.scripts.replay_store import save_replay
from eval.scripts.run_replay import block_network, config_hash, score_rankings
from eval.scripts.stats import bootstrap_mean, compare_paired


def _item(question_id: str, *chunk_ids: str) -> GoldItem:
    return GoldItem(question_id, "", "q", "", "", chunk_ids, "", "", "", "")


def test_ranx_scores_match_the_project_metrics():
    pytest.importorskip("ranx", reason="uv sync --group eval")
    # Ids deliberately unsorted: ranx must not reorder the questions.
    items = [_item("Q3", "a"), _item("Q1", "b", "c"), _item("Q2", "z")]
    ranking = {"Q3": ["x", "y", "a"], "Q1": ["c", "x", "b"], "Q2": ["x", "y"]}
    scores = score_rankings(items, {"cfg": ranking})["cfg"]

    expected = aggregate([score_item(item, ranking[item.id]) for item in items])
    for k in (1, 5, 10):
        assert sum(scores[f"recall@{k}"]) / 3 == pytest.approx(expected[f"recall@{k}"])
    assert sum(scores["MRR@10"]) / 3 == pytest.approx(expected["mrr"])
    assert scores["MRR@10"] == pytest.approx([1 / 3, 1, 0])
    # Q1: gold at ranks 1 and 3 -> (1 + 1/2) / (1 + 1/log2(3))
    assert scores["nDCG@10"] == pytest.approx([0.5, 0.919721, 0], abs=1e-6)


def test_bootstrap_is_reproducible_and_contains_the_mean():
    values = [0, 1, 1, 0, 1, 1, 1, 0, 1, 1]
    first = bootstrap_mean(values)
    assert first == bootstrap_mean(values)
    assert first.low < first.mean == 0.7 < first.high


def test_bootstrap_of_equal_values_has_zero_width():
    estimate = bootstrap_mean([1, 1, 1])
    assert (estimate.low, estimate.high) == (1, 1)


def test_paired_p_value_is_exact_on_a_small_set():
    """6 wins, no loss: only the all-plus and all-minus sign flips of the 6
    differing questions are as extreme, so p = 2 / 2**6."""
    comparison = compare_paired([0, 1] * 6, [1] * 12)
    assert comparison.p_value == pytest.approx(2 / 2**6)
    assert (comparison.wins, comparison.ties, comparison.losses) == (6, 6, 0)
    assert comparison.diff.mean == 0.5


def test_paired_p_value_is_reproducible_when_sampled():
    before, after = [0, 1, 0, 1] * 10, [1, 1, 0, 0] * 5 + [1] * 20
    assert compare_paired(before, after) == compare_paired(before, after)


def test_paired_comparison_rejects_different_lengths():
    with pytest.raises(ValueError):
        compare_paired([1, 0], [1, 0, 1])


def test_config_hash_ignores_key_order_but_not_values():
    assert config_hash({"a": 1, "b": 2}) == config_hash({"b": 2, "a": 1})
    assert config_hash({"a": 1}) != config_hash({"a": 2})


def test_block_network_refuses_non_loopback(monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", socket.socket.connect)  # restored after the test
    block_network()
    with socket.socket() as s, pytest.raises(OSError, match="blocked"):
        s.connect(("192.0.2.1", 80))


def test_save_replay_appends_runs(tmp_path):
    db = tmp_path / "eval.db"
    for replay_id in ("r1", "r2"):
        save_replay(
            db,
            replay_id=replay_id,
            provenance={"gold_hash": "g", "chunks_hash": "c", "git_commit": "x", "git_dirty": 0},
            configs={"dense": {"depth": 10}},
            config_hashes={"dense": "h"},
            question_ids=["Q1", "Q2"],
            scores={"dense": {"recall@10": [1.0, 0.0]}},
            latencies_ms={"dense": {"Q1": 5.0, "Q2": 6.0}},
            rankings={"dense": {"Q1": ["a"], "Q2": ["b"]}},
        )
    connection = sqlite3.connect(db)
    rows = connection.execute(
        "SELECT replay_id, question_id, metrics_json FROM eval_items JOIN eval_runs USING (run_id) "
        "ORDER BY replay_id, question_id"
    ).fetchall()
    connection.close()
    assert [row[:2] for row in rows] == [("r1", "Q1"), ("r1", "Q2"), ("r2", "Q1"), ("r2", "Q2")]
    assert json.loads(rows[1][2]) == {"recall@10": 0.0}
