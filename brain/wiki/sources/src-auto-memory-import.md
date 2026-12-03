---
id: src-auto-memory-import
type: source
title: Claude Code auto-memory import
summary: Project entries of the Claude Code auto-memory imported into brain/ at initialisation.
origin: internal
kind: agent_memory
access: ~/.claude/projects/-Users-michel-Dev-bergson-rag/memory (imported 2026-12-02)
consulted_on: 2026-12-02
entities: []
---

Imported:
- ci-has-no-processed-data.md -> rule-fast-tests-no-processed-data
- frozen-judge-v3.md, judge-baseline-predates-parse-repair.md -> exp-judge-baseline-v3, lim-judge-polarity-blind
- judge-negation-opt-results.md -> exp-judge-negation-opt
- gen-citation-variants.md -> exp-gen-citation-variants, dec-citation-example-prompt

Not imported, obsolete with local generation (2026-12-02):
- generation-prompt-focus.md: the owner optimised generation.answer only, judged by frozen judge v3.
- generation-determinism.md: Ollama replayed answers per repeat across runs; reruns measured judge noise only.
- baseline-noise-floor-via-python.md: noise floor computed with noise_floor() since the compare CLI refuses reruns.

Kept in the auto-memory (collaboration): brain-owns-project-knowledge.md.
