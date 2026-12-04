---
id: lim-edition-pagination-mismatch
type: limitation
title: Text and pagination from different editions
summary: Text comes from UQAC (PUF reprints 1948-1970) while page numbers follow Gallica facsimiles.
status: open
created: &id001 2026-12-02
updated: 2026-12-04
verified: unchecked
entities:
- brick-tei-ingestion
sources:
- src-audit-01-codebase-audit
- src-user-direction-2026-12-04
affects:
- brick-tei-ingestion
severity: medium
origin: inherited
---

Cited pages may not match the text's edition. Also: Le Rire dated 1932 vs 1924 edition (the EDIC sourceDesc copied from ES is fixed in the pinned corpus). See q-citation-pagination-edition, q-essai-date.
