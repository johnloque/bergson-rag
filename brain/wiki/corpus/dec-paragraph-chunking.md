---
id: dec-paragraph-chunking
type: decision
title: One chunk per paragraph, within sections
summary: Each chunk is one TEI paragraph, no overlap, never crossing a section boundary (2,164 chunks).
status: active
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-tei-ingestion
- concept-passage
sources:
- src-legacy-roadmap
- src-audit-01-codebase-audit
decided_on: 2026-08-14
rejected_options:
- hierarchical parent/child chunks (claimed by the legacy roadmap, never built)
---

Paragraph granularity and section respect are kept by the audit. Consequence: very long chunks (lim-long-paragraphs); sub-spans are proposed in dec-citable-spans. decided_on = creation of chunking.py.
