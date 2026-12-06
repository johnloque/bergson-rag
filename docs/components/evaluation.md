# Evaluation and monitoring

Status as of 2026-12-06. Derived from `brain/wiki/evaluation/`; the memory is the source of truth.

## In place

- **Gold set.** 12 questions (`eval/gold_dataset.csv`), keyed on paragraph ids.
- **Retrieval metrics without a judge.** recall@k, MRR and breakdowns by category
  (`eval/scripts/metrics.py`, `run_eval.py`, sweeps and reranking comparison).
- **Offline replay** (`uv run --group eval python -m eval.scripts.run_replay`; add `--download-models`
  once on a new machine). Validated by spike S7.
  - Compares dense, sparse, hybrid and hybrid + rerank: recall@k, nDCG@10, MRR@10, latency.
  - Metrics come from ranx; bootstrap intervals and paired permutation tests come from scipy, because
    ranx's Fisher test is not reproducible.
  - Each configuration runs twice and must give identical rankings; non-loopback connections are blocked.
  - 85 s for 12 questions (about 4 min expected for 40).
  - Output: a Markdown report, and `eval_runs` and `eval_items` tables in `data/eval.db` (not versioned),
    each configuration identified by a `config_hash`.
- **Measured (n = 12).** recall@10 / nDCG@10: dense 0.833 / 0.615, sparse 0.833 / 0.711, hybrid
  0.917 / 0.767, hybrid + rerank 0.917 / 0.853. No difference is significant at this size.
- **Reports** in `eval/results/` (since August 2026).

The RAGAS judge, the judge calibration set (with negation perturbations) and the judge and prompt
selection tooling built for local generation were deleted on 2026-12-04, not archived (decided that day);
they remain in git history, reusable to test an independent judge if one is kept.

## Known limitations

- **The gold set is small** (12 questions out of 50 targeted) and only covers definitional and factual
  questions.
- **A small local judge was not reliable** (lesson of the v0): blind to polarity inversions, and the
  RAGAS context metrics were saturated (0.97–1.00).
- **No monitoring**: no latencies, no per-stage traces, no request id.

## To implement (proposed)

- **Retrieval-first evaluation, without a judge.**
  - **Question set**: 40 typed questions in YAML (exact, semantic, terminological, relational,
    multi-work, image, unanswerable), including the 12 current ones.
  - **Metrics to add**: nDCG@10 on graded judgments over a pooled top 10 (binary today), work coverage,
    abstention.
- **Judge-free citation checks**: the cited id was returned, the quote appears verbatim after
  normalisation, the page matches, and the share of cited sentences is measured. They apply to every
  model behind OpenCode or Claude Code, and serve to compare them (spike S8).
- **Regression gate**: at most 1 item of recall@10 lost, and p95 latency up by 20 % at most.
- **Monitoring**: `tool_calls` and `review_events` in SQLite, shown in a `/monitoring` screen or
  Datasette.
- **Steps.**
  - Priorities (decided on 2026-12-04): P0 retrieval metrics with intervals (phase 1), P1 judge-free
    trace metrics (phase 4); P2 claim-level citation support and P3 per-question rubrics stay leads.
  - Phase 1: write 18 to 28 new questions, run the 4-configuration baseline.

## Open questions

Does an independent judge still add value when an agent generates? The default hypothesis has three
layers:

1. retrieval metrics, which are the core;
2. deterministic citation checks;
3. an optional judge, stronger than the v0 local one and separate from the generating agent, tested on the
   calibration set kept in git history.
