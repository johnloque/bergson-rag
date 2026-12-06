---
id: lim-ranx-fisher-not-reproducible
type: limitation
title: ranx's Fisher test ignores its seed
summary: ranx 0.3.21's Fisher randomization test gives a different p-value on each call with the same seed.
status: treated
created: 2026-12-06
updated: 2026-12-06
verified: checked
verified_on: 2026-12-06
entities:
- stack-ranx
- brick-retrieval-metrics
sources:
- src-user-direction-on-spike-s7-results
affects:
- stack-ranx
severity: low
origin: observed
revealed_by:
- exp-s7-eval-tool
treated_by:
- dec-eval-priorities
---

Five calls with seed 42 gave p from 0.022 to 0.041 where the exact value is 0.03125; a single numba thread does not help. The replay uses scipy's paired permutation test instead (exact up to 13 questions, seeded beyond).
