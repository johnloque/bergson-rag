---
id: dec-extraction-only-at-query-time
type: decision
title: Relations are extracted only at query time
summary: 'No extraction over the whole corpus: relations are extracted only on the passages a question needs; phase
  6 keeps the terms and the schema.'
status: active
created: &id001 2026-12-17
updated: *id001
decided_on: *id001
verified: checked
verified_on: *id001
entities:
- brick-ontology-graph
sources:
- src-user-direction-on-the-roadmap-after-s9
rejected_options:
- extraction over the whole corpus, on hold (dec-cooccurrence-candidate-tool) rather than removed
---

## Context

S9 (exp-s9-graph-queries) gave the v2 graph no advantage; the graph is now built for each question (dec-query-time-reasoning-graph).

## Choice

The user removed extraction over the whole corpus from the roadmap, gazetteers and the start with two works included. Relations are extracted by the agent, with the question's intent, on the passages it reads.

## Consequences

ms-phase6-ontology keeps what query-time extraction needs: schema v2 and its definitions, computed Termes (salient nouns), the rule for attested lines. The 888 S9 relations stay in eval/s9/ as test material.

2026-12-26: the rule for attested lines is dropped and the Termes are no longer a priority (dec-the-schema-serves-the-trace-only).
