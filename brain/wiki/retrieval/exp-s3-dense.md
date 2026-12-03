---
id: exp-s3-dense
type: experiment
title: 'Spike S3: why the dense channel misses framed queries'
summary: Test short spans, de-framed queries and Qwen3-Embedding against BGE-M3.
status: planned
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-dense-retrieval
- stack-bge-m3
- stack-qwen3-embedding
sources:
- src-audit-03-refactoring-plan
tests:
- brick-dense-retrieval
- stack-qwen3-embedding
---

Success: dense alone finds at least 8 of 12 items in its top 10 with the best variant; encoding time measured.
