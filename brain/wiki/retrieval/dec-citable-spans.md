---
id: dec-citable-spans
type: decision
title: Short citable spans instead of whole paragraphs
summary: 'Superseded: hits return a passage id plus a short span with offsets; children spans indexed, parent read.'
status: superseded
created: 2026-12-02
updated: 2026-12-07
verified: partial
verified_on: 2026-12-02
entities:
- concept-citable-span
- brick-retrieval-service
- brick-citation-verification
sources:
- src-audit-01-codebase-audit
- src-audit-03-refactoring-plan
- src-user-direction-on-spike-s5-and-the-mcp-tools
rejected_options:
- cite whole paragraphs by id
decided_on: 2026-12-07
---

Superseded for what `search` returns. Still valid: results carry word offsets and verbatim text, which allows quote checks. Indexing short spans against long-paragraph dilution (lim-long-paragraphs) stays a phase 5 experiment.
