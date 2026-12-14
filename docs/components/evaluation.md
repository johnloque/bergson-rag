# Evaluation and monitoring

Status as of 2026-12-07. Derived from `brain/wiki/evaluation/`; the memory is the source of truth.

## In place

- **Question set.** 40 typed questions in `eval/questions.yaml`, the only reference, keyed on paragraph
  ids.
  - Types: semantic 9, relational 7, image 6, terminological 6, multi-work 5, unanswerable 4, exact 3.
  - Passages are graded 2 (central: answers the question), 1 (useful) or 0 (judged irrelevant, listed
    under `irrelevant`). A passage in neither list was never judged. An unanswerable question has type
    `sans_reponse`, `ground_truth: none` and no passage.
  - Loading (`eval/scripts/question_set.py`) fails if a quote is missing from its paragraph or if a name
    declared absent occurs in the corpus.
- **Offline replay** (`uv run --group eval python -m eval.scripts.run_replay`; add `--download-models`
  once on a new machine). Validated by spike S7.
  - Compares dense, sparse, hybrid and hybrid + rerank: recall@k, MRR@10, graded
    nDCG@10, latency.
  - Work coverage@10 for multi-work questions: share of the expected works with a central passage.
  - Abstention: a question is flagged when its best rerank score is in the lowest confidence tier.
  - Metrics come from ranx; bootstrap intervals and paired permutation tests come from scipy, because
    ranx's Fisher test is not reproducible.
  - Each configuration runs twice and must give identical rankings; non-loopback connections are blocked.
  - About 4 min for 40 questions.
  - Output: a Markdown report, and `eval_runs` and `eval_items` tables in `data/eval.db` (not versioned),
    each configuration identified by a `config_hash`.
- **Measured** (40 questions, 36 answerable; pooled passages judged for 5 of them, so provisional).

  | Configuration | recall@1 | recall@10 | MRR@10 | nDCG@10 |
  |---|---|---|---|---|
  | dense | 0.611 | 0.917 | 0.711 | 0.622 |
  | sparse | 0.556 | 0.861 | 0.672 | 0.640 |
  | hybrid | 0.639 | 0.972 | 0.764 | 0.718 |
  | hybrid + rerank | 0.778 | 0.972 | 0.849 | 0.777 |

  - nDCG@10, uncorrected: dense to hybrid p = 0.013, sparse to hybrid p = 0.043, hybrid to rerank
    p = 0.005. Only the last passes the strictest correction, and the remaining judgments can change it.
  - Abstention: all 4 unanswerable questions flagged, and 5 of 36 answerable ones wrongly flagged.
  - Q009 is found by no configuration.
- **RRF sweep** (`eval/scripts/run_hyperparam_sweep.py`): explores the fusion constant k with
  the engine's 50 candidates per channel (`--prefetch` to change it), without significance tests.
- **Reports** in `eval/results/` (since August 2026).

The RAGAS judge, the judge calibration set (with negation perturbations) and the judge and prompt
selection tooling built for local generation were deleted on 2026-12-04, not archived (decided that day);
they remain in git history, reusable to test an independent judge if one is kept.

### What counts as found

Decided on 2026-12-07 (`dec-central-passages-count-as-found` in `brain/`).

| Metric | Grade 2 | Grade 1 | Grade 0 or never judged |
|---|---|---|---|
| recall@k, MRR@10, work coverage@10 | found | ignored | ignored |
| nDCG@10 | weight 2 | weight 1 | weight 0 |

- A useful passage alone does not make a question "found". Otherwise recall would rise with every batch
  of judgments while the engine stays the same.
- Every answerable question needs at least one central passage; loading checks it.
- The report gives the number of never judged passages in each configuration's top 10.
- recall and MRR of earlier reports counted grade 1 passages, so they are not directly comparable.

### How passages are judged

Decided on 2026-12-07 (`dec-sampled-blind-review` in `brain/`).

1. The agent grades every passage found in the top 10 of a configuration, without seeing which one. The
   origin of each grade is recorded.
2. The user grades about 40 of them at random, without seeing the agent's grade. At most 1 may differ by
   two steps (0 against 2); otherwise the guideline is revised and a new sample is drawn. Done on
   2026-12-13 with 20 passages (none may differ by two steps): accepted, none did; 10 of 20 differ by
   one step (6 up, 4 down), weighted kappa 0.62.
3. Unreviewed grades are redrawn about 1,000 times from the measured errors. A conclusion is robust if it
   holds in at least 95% of the draws; the user reviews more only where it does not.
4. Where a conclusion is fragile, the user grades blind the passages that weigh most on it. Done on
   2026-12-14 for the reranker against hybrid: 20 passages, 40% of the weight, 16 of 20 agree with the
   agent (kappa 0.73). These grades are fixed in the simulation but do not count in the error rates,
   since they were not drawn at random.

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

- **Robustness to grading errors** (`eval/scripts/simulate_judgments.py`): the p-value covers the choice
  of questions, not the grades. Each draw builds a plausible set of grades: for every agent grade the
  user has not reviewed, the true grade is drawn from P(user grade | agent grade). The percentage is the
  share of 1,000 draws where the conclusion still holds: a significant difference stays significant in
  the same direction, a non-significant one stays non-significant. Robust means at least 95%.
- **Prior**: the error rates come from only 20 random comparisons, so they are uncertain. In Bayes's
  terms, the hypothesis is "the agent's error rates are θ" and the data are the blind comparisons. The
  prior, a Dirichlet with 0.5 added to each cell (Jeffreys), counts every error as already seen half a
  time. Each draw first takes plausible rates from the posterior, then the grades. An error never
  observed (agent 0, user 2) keeps a small chance (about 6%). Without a prior (0) the raw frequencies
  are taken as exact: the optimistic bound. Both are reported; quote the prior 0.5 one.
- **Weight of a passage** (`eval/scripts/pick_fragile_passages.py`): how much the per-question difference
  between two configurations (nDCG@10 and MRR@10) would move if the passage's grade were another,
  each alternative grade weighted by how often the blind review saw the agent err that way. A passage in
  the top 10 of only one configuration weighs most; one ranked alike in both weighs little.

Details: `rule-read-replay-statistics` and `dec-sampled-blind-review` in `brain/`.

## Known limitations

- **The question set is still small and partly judged**: 3 to 9 questions per type, and 461 of the 526
  pooled top 10 passages are unjudged and count as irrelevant, so nDCG@10 is provisional.
- **A small local judge was not reliable** (lesson of the v0): blind to polarity inversions, and the
  RAGAS context metrics were saturated (0.97–1.00).
- **No monitoring**: no latencies, no per-stage traces, no request id.

## To implement

- **Pooled judgments** (in progress): 5 of 36 questions are fully judged. The agent has graded the 461
  remaining passages; the blind review of 20 random ones was accepted on 2026-12-13, and the user graded
  the 20 weighing most on the reranker on 2026-12-14 (16 of 20 agree). With those fixed, the simulation
  (`eval/scripts/simulate_judgments.py`) finds the reranker's gain over hybrid robust on nDCG@10 (97-100% of
  draws) and MRR@10 (100%). Left: move the grades, with their origin, into `questions.yaml`.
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
