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

2026-12-18, seen on virtuel (133 occurrences, whole corpus, 8 s plus 5 s of loading): the two groups follow number, not sense (95 of 97 singular, 35 of 36 plural; silhouette 0.14). Subtracting the mean vector of each form gives four groups that read as uses (action of the body in MM, time and space in DS, state or image in MM and ES, latent in 2S, EC and PM), with a weaker structure (0.05). Whether possible has the same bias is not checked. The user decided: the correction by form is an option of `sort_uses`, with no validation step; the agent judges, and the absence of clear groups is itself a signal.

2026-12-18, served as `sort_uses`. Possible has the same bias, in part (57 of its 71 plurals in one group). Corrected, its smaller group (109, 60 of them in PM) gathers the possible set against the real and the predicate (n'est possible que si), the larger one the epithet and the set phrases. Neither corrected cut is clearer than a cloud without groups (0.052 against 0.056; 0.070 against 0.074), though both can be read: the figure does not replace the contexts.
