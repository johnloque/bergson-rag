---
id: lim-scattered-config
type: limitation
title: Configuration scattered in constants
summary: URLs, k values, models and thresholds live in module constants and env vars; no single config file.
status: open
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-http-api
- brick-hybrid-fusion
- brick-reranking
sources:
- src-audit-01-codebase-audit
affects:
- brick-http-api
- brick-hybrid-fusion
- brick-reranking
severity: low
origin: observed
---

QDRANT_URL is hard-coded in scripts/build_index.py. Phase 3 proposes a config.toml.
