---
id: task-judge-the-unjudged-pooled-passages
type: task
title: Judge the unjudged pooled passages
summary: Triage the 526 unjudged passages of the pooled top 10, submit the plausible ones to the user,
  grade them 1 or 2.
status: done
done_on: 2026-12-14
priority: p1
created: 2026-12-07
updated: 2026-12-13
entities:
- concept-question-set
- ms-phase1-eval-baseline
milestone:
- ms-phase1-eval-baseline
---

Method: dec-sampled-blind-review. The agent has graded the 461 passages left after batch 1. The 40 blind passages
were drawn separately within each agent grade, so error rates are computed per grade, not over the 40 together.
`1934_PM_p120` (Q004) was left out of the draw because its grade had been shown to the user.

Done 2026-12-13: 20 blind grades, acceptance, simulation (src-simulation-of-the-agent-s-grading-errors-on-the-re).
Step 5: eval/judgments_blind2.md, 20 passages picked by eval/scripts/pick_fragile_passages.py for rerank vs
hybrid (40% of the weight of 303 grades). Done 2026-12-14: the user graded it (16/20 agreement, kappa 0.73); the simulation now finds the reranker's gain robust (src-simulation-of-the-agent-s-grading-errors-on-the-re). Branch merged with main and migrated to the stable ids.

Done 2026-12-14: eval/scripts/merge_judgments.py wrote the 461 grades into questions.yaml (user's grade where the blind reviews gave one; `by: agent`, `doubtful`, `irrelevant_by_agent` otherwise). load_questions(agent_grades=False) gives the user's grades only, for the simulation. Replay 20261214T152929Z (260 s): no unjudged passage left in any top 10; hybrid_rerank nDCG@10 0.840, MRR@10 0.940; hybrid 0.728 / 0.819; rerank gain p 0.0002 (nDCG@10) and 0.008 (MRR@10).
