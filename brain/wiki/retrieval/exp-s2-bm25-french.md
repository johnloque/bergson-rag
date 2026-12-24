---
id: exp-s2-bm25-french
type: experiment
title: 'Spike S2: BM25 tokenisation for French'
summary: Snowball stems, spaCy lemmas or raw tokens; effect of stopwords after stemming; exact phrase search.
status: planned
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-sparse-bm25
- stack-snowballstemmer
- stack-spacy
sources:
- src-audit-03-refactoring-plan
tests:
- brick-sparse-bm25
---

2026-12-17: only tunes the BM25 channel inside the hybrid search (dec-hybrid-search-atomic-tool); no BM25-only tool.

Pick the best recall@10; report a gap only beyond 2 items. Answers q-bm25-stems-vs-lemmas.
