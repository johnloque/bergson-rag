---
id: dec-hybrid-retrieval
type: decision
title: Hybrid BM25-Snowball + BGE-M3 fused by RRF
summary: Retrieval fuses BM25 on French Snowball stems and BGE-M3 dense vectors with RRF (k=1) in Qdrant.
status: active
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-sparse-bm25
- brick-dense-retrieval
- brick-hybrid-fusion
- stack-snowballstemmer
- stack-bge-m3
- stack-qdrant
sources:
- src-legacy-roadmap
- src-audit-01-codebase-audit
decided_on: 2026-08-15
rejected_options:
- corpus-trained FastText query expansion
justified_by:
- exp-hyperparam-sweep-n10
---

Stems vs spaCy lemmas for BM25 was never measured (q-bm25-stems-vs-lemmas). k=1 rests on a 10-item sweep, not swept again since; docstring corrected on 2026-12-28.
