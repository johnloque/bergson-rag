---
id: dec-the-schema-serves-the-trace-only
type: decision
title: The ontology schema serves the trace only
summary: The schema stays as the closed list of relations of a trace; rule for attested lines dropped,
  computed Termes at p2, annotation guide kept as an archive.
status: active
created: &id001 2026-12-26
updated: *id001
decided_on: *id001
verified: unchecked
entities:
- brick-ontology-graph
- brick-call-tracing
- ms-phase6-ontology
sources:
- src-user-direction-on-precision-before-interpretation
rejected_options:
- remove the schema and the relations of the traces
- keep the rule of two agreeing runs for query-time relations
---

## Context

The user asked on 2026-12-26 whether the ontology still serves. In the code, src/trace/service.py alone reads knowledge/schema.yaml, for the relations write_trace accepts; the quote is checked word for word, the reading is not. 18 of the 20 local traces hold relations, 17 at most in one. Nothing shows that writing them improves the answers: what they bring is an inquiry that can be checked.

## Choice

Advice of the agent, accepted by the user on 2026-12-26:

1. Keep the schema and the relations in the traces: cheap, and they keep what the author says apart from what the agent interprets (dec-the-ontology-holds-no-interpretation).
2. Drop the rule for attested lines (explicit cue and two agreeing runs). It was made for a graph of the whole corpus; the agent reads once, for one question. An explicit cue is still required by the skill.
3. The computed Termes (task-compute-the-termes-from-salient-nouns) are no longer a priority: they do not depend on the graph and may help spot the words that matter in a question, but no present need asks for them.
4. knowledge/bergson/annotation_guide.yaml stays as an archive: only tests/test_schema.py and the finished trials S4 and S9 use it.

## Consequences

- No graph of the whole corpus is planned: S9 showed no gain on two questions repeated three times, an absence of proof rather than a refutation (exp-s9-graph-queries).
- Amends what dec-extraction-only-at-query-time left to ms-phase6-ontology.
