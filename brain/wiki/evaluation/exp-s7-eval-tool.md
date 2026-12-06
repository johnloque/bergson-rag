---
id: exp-s7-eval-tool
type: experiment
title: 'Spike S7: evaluation tooling'
summary: 'Passed: deterministic offline replay of 4 configurations in 85 s; ranx for metrics, scipy for intervals and tests.'
status: done
created: &id001 2026-12-02
updated: 2026-12-06
verified: checked
verified_on: 2026-12-06
entities:
- stack-ranx
- brick-retrieval-metrics
sources:
- src-audit-03-refactoring-plan
- src-user-direction-2026-12-04
- src-retrieval-replay-report-n-12-spike-s7
- src-user-direction-on-spike-s7-results
tests:
- stack-ranx
- dec-retrieval-first-eval
verdict: Adopt the replay for phase 1, with ranx for metrics only; no difference is significant at n=12.
decides:
- dec-eval-priorities
- lim-ranx-fisher-not-reproducible
- dec-rerank-batch-size
---

Success: full replay under 5 min, Markdown and SQLite output, no network call. All met.

- Replay (`eval/scripts/run_replay.py`): 85 s for 12 questions, each configuration run twice, non-loopback connections blocked. About 4 min expected at 40 questions (estimate).
- recall@10 / nDCG@10: dense 0.833 / 0.615, sparse 0.833 / 0.711, hybrid 0.917 / 0.767, hybrid + rerank 0.917 / 0.853. Largest evidence: nDCG@10 of rerank over hybrid, +0.086, p = 0.0625. Q009 is found by none.
- The project's recall@k is ranx's `hit_rate`, not its `recall`.
- ranx pulls 21 packages: kept in the `eval` dependency group, out of the Docker image.
- fastembed caches BM25 files in the system temp folder, which had been emptied; the replay uses `models_cache/`.
