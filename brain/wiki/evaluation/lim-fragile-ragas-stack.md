---
id: lim-fragile-ragas-stack
type: limitation
title: Fragile RAGAS/LangChain pins
summary: ragas and langchain-community are pinned below their latest versions because of a broken upstream import.
status: open
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- stack-ragas
- stack-langchain-community
sources:
- src-audit-01-codebase-audit
- src-dependency-files
affects:
- stack-ragas
- stack-langchain-community
severity: medium
origin: inherited
---

Disappears when phase 9 drops them (ms-phase9-local-llm-cleanup).
