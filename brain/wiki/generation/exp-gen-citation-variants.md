---
id: exp-gen-citation-variants
type: experiment
title: Citation variants of the generation prompt
summary: With Mistral 7B, a shown cited example works and a reworded instruction does not; v2 promoted 2026-10-13.
status: done
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-local-generation
- brick-prompt-versioning
- stack-mistral-7b
sources:
- src-auto-memory-import
- src-eval-results
tests:
- brick-local-generation
verdict: 'Example without attribution: 28/36 answers cite, faithfulness 0.86; still one citation per answer, never
  per sentence.'
decides:
- dec-citation-example-prompt
---

The 7B copied surface features of the example ("Selon Bergson" opener). Obsolete with local generation.
