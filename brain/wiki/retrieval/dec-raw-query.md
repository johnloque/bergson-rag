---
id: dec-raw-query
type: decision
title: Raw query, no reformulation
summary: 'Queries are searched as typed: no LLM rewrite, synonym expansion or decomposition.'
status: active
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-hybrid-fusion
- concept-question-set
sources:
- src-legacy-roadmap
- src-audit-01-codebase-audit
decided_on: 2026-08-15
rejected_options:
- LLM query rewrite
- hand-curated framing-word filter before the dense embedder
---

Revisit only once a larger question set can measure it. With the agent, reformulation can happen client-side (the agent issues several searches). decided_on = creation of hybrid.py, which documents the choice.
