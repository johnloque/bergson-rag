---
id: exp-gliner-term-spotting
type: experiment
title: 'Spike: GLiNER for LLM-free term spotting in French'
summary: Run multilingual GLiNER over the corpus with free-text types; compare candidate terms with agent
  extraction; check licence and speed.
status: planned
created: &id001 2026-12-04
updated: *id001
verified: unchecked
tests:
- stack-gliner
entities:
- stack-gliner
- brick-ontology-graph
sources:
- src-user-direction-2026-12-04
- src-zaratiana2023gliner
---

## Question

Can a local GLiNER model list candidate Bergson terms (multi-word included) without an LLM, well enough to seed the term inventory and lookup_terms, and to flag terms the agent missed?

## Protocol

Multilingual checkpoint, free-text types (philosophical concept, author, work, doctrine), all 2,164 passages; compare with agent-extracted terms on the same passages (overlap, terms found only by one side); time per passage on the dev machine; checkpoint licence. French is not evaluated in the paper (src-zaratiana2023gliner).

## Result

Planned.
