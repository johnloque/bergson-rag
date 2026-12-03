---
id: exp-judge-negation-opt
type: experiment
title: Polarity rule in the judge prompt
summary: A polarity rule plus few-shot example left the gate unchanged and collapsed the faithful mean 0.671 to
  0.175.
status: done
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-faithfulness-judge
- stack-mistral-7b
sources:
- src-auto-memory-import
- src-eval-results
tests:
- brick-faithfulness-judge
verdict: 'Rejected 2026-10-12: the judge turned literalist instead of polarity-aware.'
decides:
- lim-judge-polarity-blind
---

Branch exp/prompt-judge-negation-opt. Lesson for any future judge: a rule phrased "even if every other word matches" pushes a 7B toward word matching.
