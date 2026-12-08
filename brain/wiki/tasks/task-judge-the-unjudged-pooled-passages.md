---
id: task-judge-the-unjudged-pooled-passages
type: task
title: Judge the unjudged pooled passages
summary: Triage the 526 unjudged passages of the pooled top 10, submit the plausible ones to the user,
  grade them 1 or 2.
status: doing
priority: p1
created: &id001 2026-12-07
updated: *id001
entities:
- concept-question-set
- ms-phase1-eval-baseline
milestone:
- ms-phase1-eval-baseline
---

Method: dec-sampled-blind-review. The agent has graded the 461 passages left after batch 1. The 40 blind passages
were drawn separately within each agent grade, so error rates are computed per grade, not over the 40 together.
`1934_PM_p120` (Q004) was left out of the draw because its grade had been shown to the user.

Left: the user's blind grades, the acceptance test, the grades with their origin in `questions.yaml`, the
simulation, a new replay.
