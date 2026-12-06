---
id: dec-eval-priorities
type: decision
title: Evaluation priorities P0 to P3
summary: 'Roadmap: P0 retrieval metrics with bootstrap intervals on about 40 questions, P1 judge-free
  trace metrics. Leads: P2 citation support, P3 rubrics.'
status: active
decided_on: 2026-12-04
created: &id001 2026-12-04
updated: 2026-12-06
verified: unchecked
entities:
- brick-retrieval-metrics
- brick-call-tracing
- stack-ranx
- brick-judge-calibration
sources:
- src-user-direction-2026-12-04
- src-chiu-2025-morebench
- src-mcp-bench-2025
- src-gao-2023-alce
- src-zheng-2023-mt-bench
- src-user-direction-on-spike-s7-results
rejected_options:
- full evaluation programme at once (rubric audits, expert guidance, judge ablations, multilingual NLI)
- Phoenix and promptfoo in the replay tooling
---

Roadmap:
- P0 (phase 1): about 40 gold questions (task-write-new-questions), recall@10, nDCG@10, MRR per question; bootstrap intervals over questions on means and on paired differences between configurations, paired tests (task-bootstrap-intervals). With 12 questions one item moves recall@10 by 8.3 points.
- P1 (phase 4): judge-free trace metrics (task-trace-metrics): calls and rounds, repeated queries, share of cited ids returned by a tool, fuzzy check of quotes against the corpus (src-mcp-bench-2025).

Leads, not scheduled:
- P2: claim-level citation support judged by the agent ('According to P, s': supported, partial, unsupported), validated on about 100 pairs (src-gao-2023-alce).
- P3: rubrics for about 10 questions, 5-8 items scored 0/1/2 with negative items, judge used only after agreement is measured (src-chiu-2025-morebench); judge from another model family than the generator (src-zheng-2023-mt-bench), run through OpenCode so the repo stays LLM-free.

Tooling: ranx for metrics only, scipy for bootstrap and paired permutation tests (since 2026-12-06, lim-ranx-fisher-not-reproducible), JSONL traces loaded into SQLite, rapidfuzz, Markdown reports; Phoenix and promptfoo dropped from S7.
