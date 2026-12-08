---
id: exp-s9-graph-queries
type: experiment
title: 'Spike S9: structured graph queries by the agent'
summary: On research subjects, does an agent writing graph queries bring better passages and links than
  search alone?
status: planned
tests:
- stack-ladybugdb
- brick-graph-channel
created: &id001 2026-12-08
updated: *id001
verified: unchecked
entities:
- brick-graph-channel
- brick-ontology-graph
- stack-ladybugdb
- stack-claude-code
- concept-ppr
sources:
- src-user-direction-on-graph-queries
- src-spike-s1-measurements
---

## Question

Two uses of the graph complement each other. Association (PPR in memory with scipy, exp-s6-ppr) ranks what surrounds a few passages. Structured queries (a pattern of relations, works and counts) return the cases that meet exact conditions. Can the agent write the second kind from a research subject, and does it help?

## Protocol

After S4 and the schema validation. Same agent, same subjects, with search alone, then with the graph; the user judges blind which passages and links are better. Candidate tool: LadybugDB, read-only, rebuilt from `knowledge/`, next to Qdrant, with a time limit per query. Success threshold to set with the user before the run.

- « Possibilité et virtualité chez Bergson »: distinctions and their change across works; "possible" also has an everyday sense.
- « À la traque des chimères métaphysiques »: the word is rare (6 passages), so the subject must be restated in Bergson's terms; linked problems, critiques and doctrines.
- « Prose fluide pour une pensée mouvante »: what Bergson says of language and images, set against how he writes; needs close reading on top of every channel, without measuring form (dec-form-analysis-out-of-scope).

Watch for queries that are valid but miss the meaning, and for conclusions drawn from an absent relation: extraction is never complete.

Speed on a synthetic ontology of 5,000 concepts and 100,000 relations, run on 2026-12-08, script not kept: 1 ms (median) for one relation counted over works, 0.3 s and up to 5 s for a three-step pattern.

## Result

Planned.
