#!/usr/bin/env python3
"""Deterministic retrieval replay (spike S7): dense, sparse, hybrid and
hybrid + rerank over eval/questions.yaml, scored with ranx, with bootstrap
intervals and paired tests (eval/scripts/stats.py). Writes a Markdown report
and appends to a SQLite history (eval/scripts/replay_store.py).

Every configuration runs twice and the rankings must match exactly. The
process refuses any non-loopback connection, so models must be cached: run
once with --download-models on a new machine.

Usage: uv run --group eval python -m eval.scripts.run_replay
Requires Qdrant running with the built index (scripts/build_index.py).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import socket
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from eval.scripts.metrics import hit_rank
from eval.scripts.provenance import git_info
from eval.scripts.question_set import CHUNKS_DIR, QUESTIONS_PATH, Question, load_questions
from eval.scripts.replay_store import save_replay
from eval.scripts.stats import N_RESAMPLES, SEED, bootstrap_mean, compare_paired

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = REPO_ROOT / "eval" / "results"
DEFAULT_DB = REPO_ROOT / "data" / "eval.db"
FASTEMBED_CACHE = REPO_ROOT / "models_cache" / "fastembed"
QDRANT_URL = "http://localhost:6333"

DEPTH = 10
# Report name -> ranx name. This project's recall@k counts a question as
# found when any one central chunk is in the top k (eval/scripts/metrics.py):
# that is ranx's hit_rate, not its recall (share of the gold chunks found).
# "-l2" ignores the grade 1 chunks, which only count in nDCG.
METRICS = {
    "recall@1": "hit_rate@1-l2",
    "recall@5": "hit_rate@5-l2",
    "recall@10": "hit_rate@10-l2",
    "nDCG@10": "ndcg@10",
    "MRR@10": "mrr@10-l2",
}
COVERAGE = "work coverage@10"
TOP_SCORE = "top rerank score"
COMPARED_METRICS = ("recall@10", "nDCG@10", "MRR@10")
COMPARISONS = (("dense", "hybrid"), ("sparse", "hybrid"), ("hybrid", "hybrid_rerank"))

Rankings = dict[str, dict[str, list[str]]]  # config -> question id -> ranked chunk ids
Scores = dict[str, dict[str, list[float]]]  # config -> metric -> values in question order


def block_network() -> None:
    """Make any TCP connection outside the loopback interface fail."""
    original = socket.socket.connect

    def connect(self: socket.socket, address):
        if self.family in (socket.AF_INET, socket.AF_INET6):
            host = address[0]
            if host not in ("127.0.0.1", "::1", "localhost"):
                raise OSError(f"network access blocked during the replay: {host}")
        return original(self, address)

    socket.socket.connect = connect


def short_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]


def config_hash(config: dict) -> str:
    return short_hash(json.dumps(config, sort_keys=True).encode())


def hash_files(paths: list[Path]) -> str:
    return short_hash(b"".join(p.name.encode() + p.read_bytes() for p in sorted(paths)))


def score_rankings(items: list[Question], rankings: Rankings) -> Scores:
    """Scores of the answerable `items`, in their order. ranx sorts by score,
    so each ranking is passed as strictly decreasing scores to keep its order,
    ties included."""
    from ranx import Qrels, Run, evaluate

    qrels = Qrels({item.id: dict(item.grades) for item in items})
    scores: Scores = {}
    for name, ranking in rankings.items():
        run = Run(
            {
                item.id: {
                    chunk_id: float(len(ranking[item.id]) - position)
                    for position, chunk_id in enumerate(ranking[item.id])
                }
                for item in items
            }
        )
        values = evaluate(qrels, run, list(METRICS.values()), return_mean=False)
        order = list(run.keys())
        scores[name] = {}
        for label, ranx_name in METRICS.items():
            by_id = dict(zip(order, values[ranx_name], strict=True))
            scores[name][label] = [float(by_id[item.id]) for item in items]
    return scores


def work_coverage(item: Question, ranking: list[str]) -> float:
    """Share of the expected works with at least one central passage in
    `ranking`. Another passage of the right work does not count."""
    found = [not chunks.isdisjoint(ranking) for chunks in item.chunks_by_work.values()]
    return sum(found) / len(found)


def per_question_metrics(
    items: list[Question], rankings: Rankings, scores: Scores, top_scores: dict[str, float]
) -> dict[str, dict[str, dict[str, float]]]:
    """config -> question id -> the metrics defined for that question."""
    answerable = [item for item in items if item.answerable]
    metrics: dict[str, dict[str, dict[str, float]]] = {}
    for name, ranking in rankings.items():
        metrics[name] = {item.id: {} for item in items}
        for position, item in enumerate(answerable):
            row = metrics[name][item.id]
            row.update({metric: values[position] for metric, values in scores[name].items()})
            if item.chunks_by_work:
                row[COVERAGE] = work_coverage(item, ranking[item.id])
    for question_id, score in top_scores.items():
        metrics["hybrid_rerank"][question_id][TOP_SCORE] = score
    return metrics


def run_configs(
    items: list[Question], searches: dict[str, Callable[[str], list[str]]]
) -> tuple[Rankings, dict[str, dict[str, float]]]:
    rankings: Rankings = {}
    latencies: dict[str, dict[str, float]] = {}
    for name, search in searches.items():
        rankings[name], latencies[name] = {}, {}
        for item in items:
            start = time.perf_counter()
            rankings[name][item.id] = search(item.query)
            latencies[name][item.id] = (time.perf_counter() - start) * 1000
    return rankings, latencies


def render_report(
    items: list[Question],
    rankings: Rankings,
    scores: Scores,
    latencies: dict[str, dict[str, float]],
    hashes: dict[str, str],
    provenance: dict[str, str | int],
    replay_id: str,
    offline: bool,
    top_scores: dict[str, float],
    abstained: set[str],
) -> str:
    import numpy as np

    def table(headers: list[str], rows: list[list[str]]) -> str:
        lines = [headers, ["---"] * len(headers), *rows]
        return "\n".join("| " + " | ".join(line) + " |" for line in lines)

    means = []
    for name in rankings:
        row = [name, f"`{hashes[name]}`"]
        for metric in METRICS:
            e = bootstrap_mean(scores[name][metric])
            row.append(f"{e.mean:.3f} [{e.low:.3f}, {e.high:.3f}]")
        times = list(latencies[name].values())
        row += [f"{np.percentile(times, 50):.0f}", f"{np.percentile(times, 95):.0f}"]
        means.append(row)

    paired = []
    for before, after in COMPARISONS:
        for metric in COMPARED_METRICS:
            c = compare_paired(scores[before][metric], scores[after][metric])
            paired.append(
                [
                    f"{before} → {after}",
                    metric,
                    f"{c.diff.mean:+.3f} [{c.diff.low:+.3f}, {c.diff.high:+.3f}]",
                    f"{c.p_value:.4f}",
                    f"{c.wins}/{c.ties}/{c.losses}",
                ]
            )

    answerable = [item for item in items if item.answerable]
    unjudged = {
        name: sum(len(item.unjudged(ranking[item.id])) for item in answerable)
        for name, ranking in rankings.items()
    }
    unanswerable = [item for item in items if not item.answerable]
    multi = [item for item in items if item.chunks_by_work]

    by_type = []
    for question_type in dict.fromkeys(item.type for item in answerable):
        positions = [i for i, item in enumerate(answerable) if item.type == question_type]
        by_type.append(
            [question_type, str(len(positions))]
            + [
                " / ".join(
                    f"{np.mean([scores[name][metric][i] for i in positions]):.3f}"
                    for metric in ("recall@10", "nDCG@10")
                )
                for name in rankings
            ]
        )

    coverage = [
        [item.id] + [f"{work_coverage(item, rankings[name][item.id]):.2f}" for name in rankings]
        for item in multi
    ]
    if multi:
        coverage.append(
            ["mean"]
            + [
                f"{np.mean([work_coverage(item, rankings[name][item.id]) for item in multi]):.2f}"
                for name in rankings
            ]
        )

    false_positives = [item for item in unanswerable if item.id not in abstained]
    false_negatives = [item for item in answerable if item.id in abstained]
    abstention = [
        [item.id, item.query.replace("|", "\\|"), f"{top_scores[item.id]:.3f}"]
        for item in (*unanswerable, *false_negatives)
    ]

    ranks = [
        [item.id, item.type, item.query.replace("|", "\\|")]
        + [str(hit_rank(rankings[name][item.id], item.central) or f">{DEPTH}") for name in rankings]
        for item in answerable
    ]
    network = "non-loopback connections blocked" if offline else "network access allowed"
    dirty = " with uncommitted changes" if provenance["git_dirty"] else ""
    return f"""# Retrieval replay {replay_id}

- Questions: {len(items)}, {len(answerable)} of them answerable
- Question set `{provenance['gold_hash']}`, chunks `{provenance['chunks_hash']}`
- Commit: `{provenance['git_commit']}`{dirty}
- Each configuration ran twice with identical rankings; {network}.

## Means with 95% intervals

{table(["config", "hash", *METRICS, "p50 ms", "p95 ms"], means)}

Answerable questions only. recall@k: at least one central passage (grade 2) in the top k; MRR@10
uses the rank of the first one. nDCG@10 also counts useful passages (grade 1) and expects every
passage, so it can be below 1 when recall@1 is 1.
Passages that were never judged count as irrelevant; in the top {DEPTH}, over all questions:
{", ".join(f"{name} {count}" for name, count in unjudged.items())}.
Percentile bootstrap over questions ({N_RESAMPLES} resamples, seed {SEED}). A zero-width
interval means every question scored the same, not certainty.

## Paired differences

{table(["comparison", "metric", "difference [95%]", "p", "wins/ties/losses"], paired)}

Two-sided paired permutation test, not corrected for the {len(paired)} comparisons.

## By question type (recall@10 / nDCG@10)

{table(["type", "n", *rankings], by_type)}

## Work coverage in the top 10 (multi_oeuvres)

{table(["id", *rankings], coverage)}

Share of the expected works with at least one central passage in the top 10.

## Abstention (hybrid_rerank)

- False positives: {len(false_positives)} of {len(unanswerable)} unanswerable questions not flagged.
- False negatives: {len(false_negatives)} of {len(answerable)} answerable questions flagged.

A question is flagged when its best rerank score falls in the lowest tier of
src/retrieval/confidence.py. Best scores of the unanswerable questions, then of the false negatives:

{table(["id", "query", "best score"], abstention)}

## Rank of the first central passage

{table(["id", "type", "query", *rankings], ranks)}
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qdrant-url", default=QDRANT_URL)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--output", type=Path, help="Markdown report path.")
    parser.add_argument(
        "--download-models", action="store_true", help="Allow network access, to fill the caches."
    )
    args = parser.parse_args()
    started = time.perf_counter()

    # Read at import time by huggingface_hub and fastembed, hence the late
    # imports below. fastembed's default cache is the system temp folder,
    # which macOS purges: the BM25 files would need the network again.
    os.environ.setdefault("FASTEMBED_CACHE_PATH", str(FASTEMBED_CACHE))
    if not args.download_models:
        os.environ["HF_HUB_OFFLINE"] = "1"
        block_network()

    from qdrant_client import QdrantClient

    from src.indexing import embeddings
    from src.retrieval import confidence, hybrid, reranking

    items = list(load_questions())
    answerable = [item for item in items if item.answerable]
    client = QdrantClient(url=args.qdrant_url)
    dense = embeddings.DenseEmbedder()
    sparse = embeddings.SparseEmbedder()
    reranker = reranking.CrossEncoderReranker()

    best: dict[str, tuple[float, str]] = {}  # query -> best rerank score and its tier

    def hybrid_rerank(query: str) -> list[str]:
        candidates = hybrid.hybrid_search(
            client, query, dense, sparse, limit=reranking.DEFAULT_RERANK_CANDIDATES
        )
        top = reranking.rerank(query, candidates, reranker)[:DEPTH]
        best[query] = (top[0].rerank_score, confidence.retrieval_confidence_tier(top))
        return [c.chunk_id for c in top]

    searches: dict[str, Callable[[str], list[str]]] = {
        "dense": lambda q: [c.chunk_id for c in hybrid.dense_search(client, q, dense, DEPTH)],
        "sparse": lambda q: [c.chunk_id for c in hybrid.sparse_search(client, q, sparse, DEPTH)],
        "hybrid": lambda q: [
            c.chunk_id for c in hybrid.hybrid_search(client, q, dense, sparse, DEPTH)
        ],
        "hybrid_rerank": hybrid_rerank,
    }
    dense_config = {
        "dense_model": embeddings.DENSE_MODEL,
        "dense_revision": embeddings._pinned_bge_m3_revision(),
    }
    sparse_config = {
        "sparse_model": embeddings.SPARSE_MODEL,
        "sparse_language": embeddings.SPARSE_LANGUAGE,
    }
    hybrid_config = {
        **dense_config,
        **sparse_config,
        "rrf_k": hybrid.RRF_K,
        "prefetch": hybrid.DEFAULT_PREFETCH_LIMIT,
    }
    rerank_config = {
        **hybrid_config,
        "reranker": reranking.RERANKER_MODEL,
        "reranker_revision": reranking._pinned_reranker_revision(),
        "rerank_candidates": reranking.DEFAULT_RERANK_CANDIDATES,
        "rerank_batch_size": reranking.rerank_batch_size(),
    }
    configs = {
        "dense": {**dense_config, "depth": DEPTH},
        "sparse": {**sparse_config, "depth": DEPTH},
        "hybrid": {**hybrid_config, "depth": DEPTH},
        "hybrid_rerank": {**rerank_config, "depth": DEPTH},
    }

    hybrid_rerank(items[0].query)  # warm-up, so latencies exclude first-call costs
    rankings, latencies = run_configs(items, searches)
    second, _ = run_configs(items, searches)
    if rankings != second:
        changed = [
            f"{n}/{q}" for n in rankings for q in rankings[n] if rankings[n][q] != second[n][q]
        ]
        sys.exit(f"non-deterministic retrieval, no report written: {', '.join(changed)}")

    scores = score_rankings(answerable, rankings)
    top_scores = {item.id: best[item.query][0] for item in items}
    abstained = {item.id for item in items if best[item.query][1] == "très faible"}
    hashes = {name: config_hash(config) for name, config in configs.items()}
    git = git_info()
    provenance: dict[str, str | int] = {
        "gold_hash": hash_files([QUESTIONS_PATH]),
        "chunks_hash": hash_files(list(CHUNKS_DIR.glob("*.json"))),
        "git_commit": git["commit"],
        "git_dirty": int(git["dirty"] != "no"),
    }
    replay_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    report = render_report(
        items,
        rankings,
        scores,
        latencies,
        hashes,
        provenance,
        replay_id,
        offline=not args.download_models,
        top_scores=top_scores,
        abstained=abstained,
    )
    output = args.output or RESULTS_DIR / f"replay_n{len(items)}_{replay_id}.md"
    output.write_text(report, encoding="utf-8")
    save_replay(
        args.db,
        replay_id=replay_id,
        provenance=provenance,
        configs=configs,
        config_hashes=hashes,
        metrics=per_question_metrics(items, rankings, scores, top_scores),
        latencies_ms=latencies,
        rankings=rankings,
    )
    print(f"Wrote {output} and {args.db} in {time.perf_counter() - started:.0f} s")


if __name__ == "__main__":
    main()
