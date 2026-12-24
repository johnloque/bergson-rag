---
id: exp-token-vectors-senses-of-a-word
type: experiment
title: 'Test: BGE-M3 token vectors sort the occurrences of a word by sense'
summary: 'Computed on demand for one word (possible) in MM, EC and PM: do the groups of occurrences match
  senses the user recognises?'
status: planned
created: &id001 2026-12-17
updated: *id001
verified: unchecked
entities:
- stack-bge-m3
- brick-ontology-graph
sources:
- src-user-direction-on-the-roadmap-after-s9
tests:
- stack-bge-m3
---

## Question

In the agent harness (dec-query-time-reasoning-graph), BGE-M3 token vectors keep one use: sorting the occurrences of a word by sense, and following a sense across works. exp-bge-m3-token-vectors-probe only separated Bergson's use from invented everyday sentences, on two words of one work. Do they separate senses inside the corpus?

## Protocol

Approved by the user on 2026-12-17, details to agree before the run. One word, possible, in Matière et mémoire, L'Évolution créatrice and La Pensée et le mouvant. Vectors computed on demand for its occurrences only, no index; time measured. Occurrences grouped without labels; each group shown with a few short contexts and its spread across works. The user judges in a few minutes whether the groups hold (for instance the everyday possible against the possible as concept, the mirage of the present in the past).

Success, to set before the run. If the groups do not hold, the tool is dropped and no occurrence collection is built.

## Result

Planned.
