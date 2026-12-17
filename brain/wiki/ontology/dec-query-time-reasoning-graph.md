---
id: dec-query-time-reasoning-graph
type: decision
title: Graph built at query time as the trace of the agent's reasoning
summary: 'No graph over the whole corpus and no PPR: the agent builds a graph for each question, as the
  trace of its reasoning, next to a question tree.'
status: active
created: &id001 2026-12-17
updated: *id001
decided_on: *id001
verified: checked
verified_on: *id001
entities:
- brick-ontology-graph
- brick-generation-harness
- brick-graph-channel
- concept-ppr
sources:
- src-user-direction-on-the-agent-harness-as-a-doctoral
- src-user-direction-on-lexical-kinship
supersedes:
- dec-ppr-propagation
rejected_options:
- a graph extracted over the whole corpus, ranked by PPR (S9 gave it no advantage; on a small graph built by the agent PPR mostly returns the seeds and confirms the agent's own links)
- judging the graph only by the final page
---

## Context

S9 (exp-s9-graph-queries) found no advantage of the v2 graph, nor of co-occurrence, over search alone on the page an agent writes. The user's aim is to mimic the preliminary work of a doctoral student in philosophy.

## Choice

- The graph is built for each question, from the passages the agent reads: links extracted with the question's intent, not in the absolute.
- It traces the path of the agent's reasoning, even when search alone already finds every passage. Two layers kept apart: relations the text states, each with its quote (dec-the-ontology-holds-no-interpretation applies there); the agent's own moves (which question led to which search, which passage raised which tension), signed as interpretation.
- Next to it, a question tree: restatement, presuppositions, tensions; questions redirected, merged or split, always tied to the user's initial question.
- No PPR. Retrieval tools give the next entry points: search, lookup_terms, fastText kinship between words, lexical fields both ways (exp-s10-lexical-kinship: from an image, its words' neighbours then the passages and concepts where they occur; from a concept, the words over-represented around it, weighted as in dec-weight-of-a-lexical-field-in-a-passage), co-occurrence with specificity, BGE-M3 token vectors.

## Consequences

- dec-ppr-modes and dec-passage-nodes-ppr are abandoned with it; exp-s6-ppr is not run; ms-phase7-graph-channel gives way to ms-phase7-agent-harness; brick-graph-channel is retired.
- Open: a typology of queries to choose tools, a stopping rule for the loop, a step that looks for what contradicts, and judging the trace rather than the page.
