---
id: src-simulation-of-the-agent-s-grading-errors-on-the-re
type: source
title: Simulation of the agent's grading errors on the replay conclusions
summary: '1,000 redraws of 441 agent grades from the 20 blind grades: rerank beats hybrid on nDCG@10 in
  91-99% of draws, on MRR@10 in about 50%.'
origin: internal
kind: report
access: eval/results/simulate_judgments_20261213T114413Z.md (Dirichlet prior 0.5), simulate_judgments_20261213T114449Z.md
  (prior 0)
consulted_on: 2026-12-13
entities:
- brick-retrieval-metrics
- concept-question-set
---

Replay 20261207T151139Z rescored with all 461 agent grades (20 replaced by the user's): hybrid_rerank vs hybrid
nDCG@10 +0.114 (p 0.001), MRR@10 +0.102 (p 0.008), recall@10 equal; hybrid vs sparse nDCG@10 +0.124 (p 0.001).
Robust (>= 95% of draws, both priors): no significant hybrid vs dense difference on any metric, hybrid above sparse
on nDCG@10, rerank equal on recall@10. Not robust: rerank above hybrid on nDCG@10 (91% with prior 0.5, 99%
without), on MRR@10 (50-52%); hybrid vs sparse on MRR@10 (p 0.050, 55-64%). The rerank gain keeps its
direction in 100% of draws; only its significance is uncertain.

2026-12-14, rerun after the user's targeted grades (eval/results/simulate_judgments_20261214T143400Z.md, prior 0;
simulate_judgments_20261214T143430Z.md, prior 0.5): 40 grades fixed (20 random, 20 targeted), 421 redrawn, error
rates still from the random 20 only. hybrid_rerank vs hybrid: nDCG@10 +0.113 (p 0.001), robust in 97-100% of draws;
MRR@10 +0.120 (p 0.005), robust in 100%. hybrid vs sparse: nDCG@10 +0.119 (p 0.001), 92-100%; MRR@10 +0.102 now not
significant (p 0.088), which holds in 98-99%. hybrid vs dense: no significant difference, robust. Replay ids migrated
to the stable passage ids (data/eval.db of main).
