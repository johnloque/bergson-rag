# Evaluation and monitoring

Status as of 2026-12-07. Derived from `brain/wiki/evaluation/`; the memory is the source of truth.

## In place

- **Question set.** 40 typed questions in `eval/questions.yaml`, the only reference, keyed on paragraph
  ids.
  - Types: semantic 9, relational 7, image 6, terminological 6, multi-work 5, unanswerable 4, exact 3.
  - Expected passages are graded 2 (central) or 1 (useful). An unanswerable question has type
    `sans_reponse`, `ground_truth: none` and no passage.
  - Loading (`eval/scripts/question_set.py`) fails if a quote is missing from its paragraph or if a name
    declared absent occurs in the corpus.
- **Offline replay** (`uv run --group eval python -m eval.scripts.run_replay`; add `--download-models`
  once on a new machine). Validated by spike S7.
  - Compares dense, sparse, hybrid and hybrid + rerank: recall@k (at least one expected
    passage), graded nDCG@10, MRR@10, latency.
  - Work coverage@10 for multi-work questions: share of the expected works with an expected passage.
  - Abstention: a question is flagged when its best rerank score is in the lowest confidence tier.
  - Metrics come from ranx; bootstrap intervals and paired permutation tests come from scipy, because
    ranx's Fisher test is not reproducible.
  - Each configuration runs twice and must give identical rankings; non-loopback connections are blocked.
  - About 4 min for 40 questions.
  - Output: a Markdown report, and `eval_runs` and `eval_items` tables in `data/eval.db` (not versioned),
    each configuration identified by a `config_hash`.
- **Measured** (40 questions, 36 answerable).

  | Configuration | recall@10 | nDCG@10 |
  |---|---|---|
  | dense | 0.917 | 0.601 |
  | sparse | 0.889 | 0.618 |
  | hybrid | 0.972 | 0.695 |
  | hybrid + rerank | 0.972 | 0.752 |

  - nDCG@10, uncorrected: dense to hybrid p = 0.015, sparse to hybrid p = 0.049, hybrid to rerank
    p = 0.054. None passes the strictest correction.
  - Abstention: all 4 unanswerable questions flagged, and 5 of 36 answerable ones wrongly flagged.
  - Q009 is found by no configuration.
- **RRF sweep** (`eval/scripts/run_hyperparam_sweep.py`): explores the fusion constant k with
  the engine's 50 candidates per channel (`--prefetch` to change it), without significance tests.
- **Reports** in `eval/results/` (since August 2026).

The RAGAS judge, the judge calibration set (with negation perturbations) and the judge and prompt
selection tooling built for local generation were deleted on 2026-12-04, not archived (decided that day);
they remain in git history, reusable to test an independent judge if one is kept.

### Reading the statistics

- **Interval**: how far a score could move with other questions of the same kind (bootstrap over
  questions). It does not cover annotation errors. Compare two configurations through the interval of
  their difference, not through the overlap of their intervals.
- **p-value**: how often a mean difference at least this large, in either direction, would appear if the
  two configurations were interchangeable on each question (paired permutation test: random sign flips
  of the per-question differences, no normal law assumed). It is not the probability that there is no
  effect.
- **p ≥ 0.05** does not reject "no effect", and does not prove it either. The report makes 9 uncorrected
  comparisons; the strictest correction puts the threshold near 0.006.

Details: `rule-read-replay-statistics` in `brain/`.

## Known limitations

- **The question set is still small and partly judged**: 3 to 9 questions per type, and 526 passages of
  the pooled top 10 are unjudged and count as irrelevant, so nDCG@10 is provisional.
- **A small local judge was not reliable** (lesson of the v0): blind to polarity inversions, and the
  RAGAS context metrics were saturated (0.97–1.00).
- **No monitoring**: no latencies, no per-stage traces, no request id.

## To implement

- **Pooled judgments**: triage the unjudged passages, then grade the plausible ones.
- **Judge-free citation checks**: the cited id was returned, the quote appears verbatim after
  normalisation, the page matches, and the share of cited sentences is measured. They apply to every
  model behind OpenCode or Claude Code, and serve to compare them (spike S8).
- **Regression gate** (decided on 2026-12-07, checked by hand for now): at most 1 item of recall@10 lost,
  and p95 latency up by 20 % at most. To automate.
- **Monitoring**: `tool_calls` and `review_events` in SQLite, shown in a `/monitoring` screen or
  Datasette.
- **Steps.**
  - Priorities (decided on 2026-12-04): P0 retrieval metrics with intervals (phase 1), P1 judge-free
    trace metrics (phase 4); P2 claim-level citation support and P3 per-question rubrics stay leads.
  - Phase 1: the questions and the 4-configuration baseline are done; the pooled judgments remain.

## Open questions

Does an independent judge still add value when an agent generates? The default hypothesis has three
layers:

1. retrieval metrics, which are the core;
2. deterministic citation checks;
3. an optional judge, stronger than the v0 local one and separate from the generating agent, tested on the
   calibration set kept in git history.
