---
id: dec-cooccurrence-candidate-tool
type: decision
title: Co-occurrence with specificity kept as a candidate tool
summary: 'S9: neither the v2 graph nor co-occurrence beat search alone; co-occurrence (inverted index, G2, no LLM)
  stays a candidate, to judge in a dialogue.'
status: active
created: &id001 2026-12-17
updated: *id001
decided_on: *id001
verified: checked
verified_on: *id001
entities:
- brick-ontology-graph
- brick-mcp-server
sources:
- src-user-direction-on-the-agent-harness-as-a-doctoral
rejected_options:
- extracting the v2 graph over the whole corpus (no gain in S9)
- dropping co-occurrence (it covers the whole corpus at no LLM cost)
---

## Context

In the S9 rerun (exp-s9-graph-queries), the rule set beforehand for the graph was not met, and co-occurrence did not improve the pages either.

## Choice

- No larger extraction; the 888 relations and schema v2 stay available.
- Co-occurrence stays a candidate tool: sentences holding a list of words with contrast or likeness cues, partners ranked by G2 over the corpus's sentences. In production, an inverted index from lemma to sentences built at ingestion, pairs and G2 computed at query time; latency not measured.
- It answers what search does not: where words meet, and more often than chance. Its natural place is the lexical survey of dec-query-time-reasoning-graph.

## Consequences

To judge in a dialogue on a question the user digs into, not on a one-shot page. Code: eval/s9/links.py.
