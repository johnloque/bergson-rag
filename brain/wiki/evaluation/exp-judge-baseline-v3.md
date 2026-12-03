---
id: exp-judge-baseline-v3
type: experiment
title: Faithfulness judge baseline v3 and freeze
summary: 'Mistral judge on a 28-item calibration set: gate 15/16, negation Q008-p1 missed; frozen with that accepted
  miss.'
status: done
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-faithfulness-judge
- brick-judge-calibration
- stack-mistral-7b
sources:
- src-auto-memory-import
- src-eval-results
tests:
- brick-faithfulness-judge
verdict: Judge blind to polarity inversion; faithful-class mean 0.67 (33% false negatives).
decides:
- lim-judge-polarity-blind
---

Runs prompt_cmp_judge_default_n28_20261011T090042Z and T103203Z; frozen 2026-10-12 (eval/frozen_judge.json, gate.passed false, exception in gate.accepted_misses). The gate overstates detection: the judge rejects the negated claim itself only on Q004-p1. Obsolete with the local judge; the calibration set remains reusable.
