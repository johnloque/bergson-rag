#!/usr/bin/env python3
"""Exploratory hyperparameter sweep over the answerable questions of
eval/questions.yaml: dense-only vs. sparse-only vs. hybrid at RRF k in
{1, 5, 10, 20, 40, 60}.

The baseline with intervals and paired tests is eval/scripts/run_replay.py.
This script compares hyperparameters without any significance test: read the
per-question rank matrix (part B) first, and the aggregate table (part A)
only as a lead to confirm.

Before any of that: the same retrieval config is run twice over the full
question set and compared exactly (chunk_ids). If the two runs don't
match, this script fails loudly instead of reporting a sweep built on top of
a nondeterministic retrieval path (relevant given the recent RRF tie-break
fix, commit ea548d0 on this branch's ancestry).

Usage: python3 -m eval.scripts.run_hyperparam_sweep [--matrix-limit 20] [--prefetch 50]
Requires Qdrant running with the built index (scripts/build_index.py).
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from qdrant_client import QdrantClient

from eval.scripts.metrics import RECALL_KS, aggregate, hit_rank
from eval.scripts.provenance import git_info
from eval.scripts.question_set import Question, load_questions
from src.indexing.embeddings import DenseEmbedder, SparseEmbedder
from src.retrieval.hybrid import (
    DEFAULT_PREFETCH_LIMIT,
    RRF_K,
    RetrievedChunk,
    dense_search,
    hybrid_search,
    sparse_search,
)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = REPO_ROOT / "eval" / "results"
QDRANT_URL = "http://localhost:6333"

RRF_K_VALUES = (1, 5, 10, 20, 40, 60)
CONFIG_NAMES = ["dense", "sparse"] + [f"hybrid_k{k}" for k in RRF_K_VALUES]

# Depth searched to establish each item's "true rank" per config. Recall@10
# is unaffected by searching deeper than 10 (a rank <=10 is the same rank
# regardless of how far past it we also looked), but MRR here counts hits
# found between rank 11 and this limit too — so MRR figures below can differ
# slightly from eval/scripts/run_replay.py, which truncates retrieval at
# top-10. This is called out again next to the aggregate table.
# It must stay well below the prefetch: hybrid_search breaks ties client-side
# among the `prefetch` fused results Qdrant returns, so only ties at that
# deeper cutoff remain nondeterministic.
DEFAULT_MATRIX_LIMIT = 20

QUERY_PREVIEW_LEN = 60


def run_config(
    client: QdrantClient,
    config_name: str,
    query: str,
    dense_embedder: DenseEmbedder,
    sparse_embedder: SparseEmbedder,
    limit: int,
    prefetch: int,
) -> list[RetrievedChunk]:
    if config_name == "dense":
        return dense_search(client, query, dense_embedder, limit=limit)
    if config_name == "sparse":
        return sparse_search(client, query, sparse_embedder, limit=limit)
    rrf_k = int(config_name.removeprefix("hybrid_k"))
    return hybrid_search(
        client,
        query,
        dense_embedder,
        sparse_embedder,
        limit=limit,
        prefetch_limit=prefetch,
        rrf_k=rrf_k,
    )


def run_all_configs(
    client: QdrantClient,
    items: list[Question],
    dense_embedder: DenseEmbedder,
    sparse_embedder: SparseEmbedder,
    limit: int,
    prefetch: int,
) -> dict[str, dict[str, list[str]]]:
    """config_name -> item.id -> ranked chunk_ids (length <= limit)."""
    return {
        config_name: {
            item.id: [
                c.chunk_id
                for c in run_config(
                    client,
                    config_name,
                    item.query,
                    dense_embedder,
                    sparse_embedder,
                    limit,
                    prefetch,
                )
            ]
            for item in items
        }
        for config_name in CONFIG_NAMES
    }


def check_determinism(
    client: QdrantClient,
    items: list[Question],
    dense_embedder: DenseEmbedder,
    sparse_embedder: SparseEmbedder,
    limit: int,
    prefetch: int,
) -> dict[str, dict[str, list[str]]]:
    """Runs every config twice over the full gold set and asserts the
    ranked chunk_id lists match exactly. Returns the first run's results
    for reuse by the sweep proper (no third pass), since equality with the
    second run is asserted before returning."""
    print("=== Determinism check (each config run twice, compared exactly) ===")
    first = run_all_configs(client, items, dense_embedder, sparse_embedder, limit, prefetch)
    second = run_all_configs(client, items, dense_embedder, sparse_embedder, limit, prefetch)

    failures = []
    for config_name in CONFIG_NAMES:
        for item in items:
            run1 = first[config_name][item.id]
            run2 = second[config_name][item.id]
            if run1 != run2:
                failures.append(f"{config_name} / {item.id}: run1={run1!r}  run2={run2!r}")

    if failures:
        print(
            "DETERMINISM CHECK FAILED — refusing to run the sweep on top of "
            "non-deterministic retrieval:",
            file=sys.stderr,
        )
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        sys.exit(1)

    print(
        f"OK — {len(CONFIG_NAMES)} configs x {len(items)} items, "
        "identical results across two runs.\n"
    )
    return first


@dataclass(frozen=True)
class MatrixRow:
    id: str
    query: str
    ranks: dict[str, int | None]  # config_name -> rank


def build_rank_matrix(
    items: list[Question], results: dict[str, dict[str, list[str]]]
) -> list[MatrixRow]:
    return [
        MatrixRow(
            id=item.id,
            query=item.query,
            ranks={
                config_name: hit_rank(results[config_name][item.id], item.central)
                for config_name in CONFIG_NAMES
            },
        )
        for item in items
    ]


def format_rank(rank: int | None, limit: int) -> str:
    return str(rank) if rank is not None else f">{limit}"


def render_matrix_table(matrix: list[MatrixRow], limit: int) -> str:
    headers = ["id", "query"] + CONFIG_NAMES
    lines = [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join(["---"] * len(headers)) + "|",
    ]
    for row in matrix:
        query_preview = row.query
        if len(query_preview) > QUERY_PREVIEW_LEN:
            query_preview = query_preview[:QUERY_PREVIEW_LEN].rstrip() + "…"
        query_preview = query_preview.replace("|", "\\|")
        cells = [row.id, query_preview] + [format_rank(row.ranks[c], limit) for c in CONFIG_NAMES]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def render_aggregate_table(items: list[Question], results: dict[str, dict[str, list[str]]]) -> str:
    headers = ["config"] + [f"recall@{k}" for k in RECALL_KS] + ["mrr", "n"]
    lines = [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join(["---"] * len(headers)) + "|",
    ]
    for config_name in CONFIG_NAMES:
        metrics = aggregate(
            [hit_rank(results[config_name][item.id], item.central) for item in items]
        )
        cells = [config_name] + [f"{metrics[f'recall@{k}']:.3f}" for k in RECALL_KS]
        cells += [f"{metrics['mrr']:.3f}", str(len(items))]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def render_report(
    items: list[Question],
    results: dict[str, dict[str, list[str]]],
    matrix_limit: int,
    prefetch: int,
    timestamp: str,
    git: dict[str, str],
) -> str:
    n = len(items)
    exploratory_banner = (
        "> **EXPLORATORY: no significance test.** Read the per-question rank matrix "
        "(part B) first: differences of one or two questions in the aggregate table "
        "(part A) are noise."
    )
    return f"""# Retrieval hyperparameter sweep — exploratory

- **Generated**: {timestamp}
- **Git commit**: `{git['commit']}` (branch `{git['branch']}`)
- **Working tree had uncommitted changes at run time**: {git['dirty']}
- **Question set**: `eval/questions.yaml`, n={n} answerable questions
- **Matrix search depth**: top-{matrix_limit} per config (see note under part A)
- **Candidates per channel before fusion**: {prefetch} (engine: {DEFAULT_PREFETCH_LIMIT})

{exploratory_banner}

## Determinism check

Every config below was run twice over the full question set before any table
was computed; ranked chunk_ids matched exactly across both runs (see
script stdout for the full log). The sweep tables reuse that verified first
run rather than a third, unverified pass.

## Part B — per-item rank matrix (primary output)

Rank of the first central (grade 2) `chunk_id` for each item, per config. `>{matrix_limit}`
means that no central chunk appeared in the top {matrix_limit} retrieved for
that config — not necessarily "never retrievable," just outside the depth
searched here.

{render_matrix_table(build_rank_matrix(items, results), matrix_limit)}

## Part A — aggregate table (exploratory)

recall@k and MRR per configuration, aggregated over all {n} questions.
**Do not read small deltas between configs here as a real ranking of
methods** — use part B to see which specific items
drive any difference. MRR is computed over the same top-{matrix_limit}
retrieval depth as the rank matrix, so it may differ slightly from
`eval/scripts/run_replay.py`, which truncates retrieval at top-10.

{render_aggregate_table(items, results)}

## Configs

- `dense`: BGE-M3 dense-only, no fusion.
- `sparse`: BM25-on-stems sparse-only, no fusion.
- `hybrid_k{{1,5,10,20,40,60}}`: dense + sparse, Qdrant-native RRF fusion at
  the given `k` (`src/retrieval/hybrid.py`). Project default: k={RRF_K}.
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--matrix-limit",
        type=int,
        default=DEFAULT_MATRIX_LIMIT,
        help=f"Search depth per config for the rank matrix (default: {DEFAULT_MATRIX_LIMIT}).",
    )
    parser.add_argument(
        "--prefetch",
        type=int,
        default=DEFAULT_PREFETCH_LIMIT,
        help="Candidates per channel before fusion (default: the engine's, %(default)s).",
    )
    parser.add_argument("--qdrant-url", default=QDRANT_URL)
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output .md path (default: eval/results/eval_hyperparam_sweep_n<N>_<timestamp>.md).",
    )
    args = parser.parse_args()
    if args.matrix_limit >= args.prefetch:
        parser.error("--matrix-limit must be lower than --prefetch")

    items = [question for question in load_questions() if question.answerable]

    client = QdrantClient(url=args.qdrant_url)
    dense_embedder = DenseEmbedder()
    sparse_embedder = SparseEmbedder()

    results = check_determinism(
        client, items, dense_embedder, sparse_embedder, args.matrix_limit, args.prefetch
    )

    now = datetime.now(UTC)
    timestamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    git = git_info()

    report = render_report(items, results, args.matrix_limit, args.prefetch, timestamp, git)

    output_path = args.output
    if output_path is None:
        file_timestamp = now.strftime("%Y%m%dT%H%M%SZ")
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        output_path = RESULTS_DIR / f"eval_hyperparam_sweep_n{len(items)}_{file_timestamp}.md"

    output_path.write_text(report, encoding="utf-8")
    print(f"Wrote {output_path}")


if __name__ == "__main__":
    main()
