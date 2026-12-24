---
id: dec-token-vectors-sort-the-uses-of-a-term
type: decision
title: BGE-M3 token vectors kept to sort the uses of a term in context
summary: 'Test on possible held at the threshold: the agent groups a term''s occurrences on demand to
  tell its conceptual use from the everyday one.'
status: active
created: &id001 2026-12-17
updated: *id001
decided_on: *id001
justified_by:
- exp-token-vectors-senses-of-a-word
rejected_options:
- dropping the tool (the test held, by the user's reading)
- relying on the determiner rule (it only separates le possible from the adjective)
verified: unchecked
entities:
- stack-bge-m3
- brick-ontology-graph
sources:
- src-user-direction-on-the-roadmap-after-s9
---

## Context

exp-token-vectors-senses-of-a-word grouped the 313 occurrences of possible in MM, EC and PM. The user read the two groups as possible raised to a concept and the everyday possible of fixed phrases, a split finer than nominalisation, and judged the test a success at the threshold.

## Choice

- BGE-M3 token vectors become an agent tool (dec-query-time-reasoning-graph): given a term, group its occurrences in context so the agent can keep the conceptual uses and follow a sense across works.
- Computed on demand, as in the test (about 20 s for 313 occurrences); prototype eval/token_senses/run.py. The groups carry no names: the agent names them from their contexts.

## Alternatives

Dropping the tool, or the determiner rule alone, which misses conceptual adjectival uses (action possible, expérience possible).

## Consequences

Tested on one word, with weak structure (silhouette 0.103) and margins at the threshold: judge it again on another term before relying on it widely. Whether to precompute an occurrence collection is not decided.
