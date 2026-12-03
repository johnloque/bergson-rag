---
id: lim-unpinned-corpus-and-images
type: limitation
title: Corpus and Docker images unpinned
summary: Corpus fetched from bergson-synoptique master head; Qdrant and Ollama images on latest.
status: open
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-tei-ingestion
- stack-qdrant
sources:
- src-audit-01-codebase-audit
affects:
- brick-tei-ingestion
- stack-qdrant
severity: medium
origin: observed
---

An upstream change would silently shift ids (lim-sequential-ids). Local copy is at a5e5b0f (2021-06-14). torch is unpinned too.
