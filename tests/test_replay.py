"""Unit tests for the retrieval replay (eval/scripts/run_replay.py, stats.py,
replay_store.py): no model, Qdrant or data/processed needed."""

from __future__ import annotations

import json
import socket
import sqlite3

import pytest

from eval.scripts.metrics import hit_rank
from eval.scripts.question_set import Question
from eval.scripts.replay_store import save_replay
from eval.scripts.run_replay import (
    block_network,
    config_hash,
    per_question_metrics,
    score_rankings,
    work_coverage,
)
from eval.scripts.stats import bootstrap_mean, compare_paired


def _item(question_id: str, *chunk_ids: str) -> Question:
    return Question(question_id, "semantique", "q", grades={c: 2 for c in chunk_ids})


def test_ranx_scores_match_the_project_metrics():
    pytest.importorskip("ranx", reason="uv sync --group eval")
    # Ids deliberately unsorted: ranx must not reorder the questions.
    items = [_item("Q3", "a"), _item("Q1", "b", "c"), _item("Q2", "z")]
    ranking = {"Q3": ["x", "y", "a"], "Q1": ["c", "x", "b"], "Q2": ["x", "y"]}
    scores = score_rankings(items, {"cfg": ranking})["cfg"]

    first_hits = [hit_rank(ranking[item.id], item.central) for item in items]
    for k in (1, 5, 10):
        assert scores[f"recall@{k}"] == [
            float(rank is not None and rank <= k) for rank in first_hits
        ]
    assert scores["MRR@10"] == pytest.approx([1 / 3, 1, 0])
    # Q1: gold at ranks 1 and 3 -> (1 + 1/2) / (1 + 1/log2(3))
    assert scores["nDCG@10"] == pytest.approx([0.5, 0.919721, 0], abs=1e-6)


def test_ndcg_prefers_the_central_passage_first():
    pytest.importorskip("ranx", reason="uv sync --group eval")
    item = Question("Q1", "semantique", "q", grades={"central": 2, "useful": 1})
    rankings = {"good": {"Q1": ["central", "useful"]}, "bad": {"Q1": ["useful", "central"]}}
    scores = score_rankings([item], rankings)
    assert scores["good"]["nDCG@10"] == pytest.approx([1])
    assert scores["bad"]["nDCG@10"][0] < 1
    # A useful passage alone does not count as found.
    assert scores["bad"]["recall@1"] == [0]
    assert scores["bad"]["recall@5"] == [1]
    assert scores["bad"]["MRR@10"] == [0.5]


def test_work_coverage_needs_an_expected_passage_of_each_work():
    by_work = {"EC": frozenset({"EC_c1", "EC_c2"}), "PM": frozenset({"PM_c1"})}
    item = Question("Q1", "multi_oeuvres", "q", chunks_by_work=by_work)
    assert work_coverage(item, ["EC_c2", "EC_c1", "PM_c9"]) == 0.5
    assert work_coverage(item, ["PM_c1", "EC_c1"]) == 1


def test_unanswerable_questions_only_get_a_top_score():
    items = [Question("Q1", "sans_reponse", "q"), _item("Q2", "a")]
    metrics = per_question_metrics(
        items,
        {"hybrid_rerank": {"Q1": ["x"], "Q2": ["a"]}},
        {"hybrid_rerank": {"recall@10": [1.0]}},
        {"Q1": 0.1, "Q2": 0.6},
    )
    assert metrics["hybrid_rerank"] == {
        "Q1": {"top rerank score": 0.1},
        "Q2": {"recall@10": 1.0, "top rerank score": 0.6},
    }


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
            metrics={"dense": {"Q1": {"recall@10": 1.0}, "Q2": {"recall@10": 0.0}}},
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
