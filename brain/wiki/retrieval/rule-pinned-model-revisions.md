---
id: rule-pinned-model-revisions
type: rule
title: Model revisions are pinned
summary: Every embedding or reranking model is pinned to a Hugging Face commit in pyproject.toml.
status: active
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- stack-bge-m3
- stack-bge-reranker
sources: &id002
- src-dependency-files
severity: recommended
verification: '[tool.bergson.model-versions] in pyproject.toml holds a revision per model used.'
applies_to:
- stack-bge-m3
- stack-bge-reranker
derives_from: *id002
---

Read at runtime by src/indexing/embeddings.py; a new model (e.g. Qwen3) gets the same treatment.
