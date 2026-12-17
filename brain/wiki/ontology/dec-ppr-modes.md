---
id: dec-ppr-modes
type: decision
title: Three propagation modes instead of free weights
summary: The user and the agent choose between close, balanced and exploratory, which only change the
  restart.
status: abandoned
created: &id001 2026-12-08
updated: 2026-12-17
verified: unchecked
entities:
- brick-graph-channel
- concept-ppr
sources:
- src-user-direction-on-lexical-kinship
decided_on: 2026-12-08
rejected_options:
- every weight adjustable by the user (results could be tuned until they confirm a prior idea)
- no setting at all
---

- All values of dec-ppr-propagation live in one versioned configuration file, changed for experiments only.
- Three modes: close (high restart), balanced (0.5), exploratory (low restart). The values of the first and the last are set in S6.
- Each result records its settings, so that it can be reproduced.
- Comparing modes is informative: a passage found in all three is solid, one found only in exploratory mode is a lead to check.

2026-12-17: abandoned with PPR (dec-query-time-reasoning-graph).
