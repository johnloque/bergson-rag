---
id: dec-citable-spans
type: decision
title: Short citable spans instead of whole paragraphs
summary: 'Proposed: hits return a passage id plus a short span with offsets; children spans indexed, parent read.'
status: proposed
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- concept-citable-span
- brick-retrieval-service
- brick-citation-verification
sources:
- src-audit-01-codebase-audit
- src-audit-03-refactoring-plan
rejected_options:
- cite whole paragraphs by id
---

Enables verbatim quote checks and eases long-paragraph dilution (lim-long-paragraphs).
