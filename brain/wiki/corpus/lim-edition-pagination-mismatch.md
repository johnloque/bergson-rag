---
id: lim-edition-pagination-mismatch
type: limitation
title: Text and pagination from different editions
summary: Text comes from UQAC (PUF reprints 1948-1970) while page numbers follow Gallica facsimiles.
status: open
created: &id001 2026-12-02
updated: *id001
verified: unchecked
entities:
- brick-tei-ingestion
sources:
- src-audit-01-codebase-audit
affects:
- brick-tei-ingestion
severity: medium
origin: inherited
---

Cited pages may not match the text's edition. Also: EDIC sourceDesc copied from ES, Le Rire dated 1932 vs 1924 edition. See q-citation-pagination-edition, q-essai-date.
