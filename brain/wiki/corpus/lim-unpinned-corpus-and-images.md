---
id: lim-unpinned-corpus-and-images
type: limitation
title: Docker images and torch unpinned
summary: Qdrant and Ollama images on latest and torch unpinned; the corpus is now pinned at bergson-synoptique 039143d.
status: open
created: &id001 2026-12-02
updated: 2026-12-04
verified: partial
verified_on: *id001
entities:
- brick-tei-ingestion
- stack-qdrant
sources:
- src-audit-01-codebase-audit
- src-user-direction-2026-12-04
affects:
- brick-tei-ingestion
- stack-qdrant
severity: medium
origin: observed
---

Corpus pinned on 2026-12-04: scripts/fetch_corpus.sh checks out 039143d, which includes the fixes for bergson-synoptique #2, #5 and #6; bump it deliberately and re-ingest, since ids are sequential (lim-sequential-ids). Images and torch remain unpinned.
