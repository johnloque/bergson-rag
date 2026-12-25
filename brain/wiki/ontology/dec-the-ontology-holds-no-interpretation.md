---
id: dec-the-ontology-holds-no-interpretation
type: decision
title: The ontology holds no interpretation
summary: 'Extract only what the text makes indisputable: no arguments, no reformulated theses of the author;
  precision before recall.'
status: active
decided_on: 2026-12-15
rejected_options:
- keep extracting arguments and sending them to review
- one normalised sentence per thesis of the author
created: &id001 2026-12-15
updated: 2026-12-16
verified: unchecked
entities:
- brick-ontology-graph
- concept-attested-relation
- concept-graduated-validation
- ms-phase6-ontology
sources:
- src-user-direction-on-precision-before-interpretation
---

## Context

Reviewing the first S4 run (exp-s4-extraction), the user found theses and argument relations artificial: many paragraphs of Bergson vary one idea without proving it, and "donc" may conclude nothing (bergson_1919_ES_s1_p24). Concepts, terms, distinctions, illustrations and mentions hold up.

## Choice

The graph finds passages; the agent and the reader interpret them.

- Argument, `premisse_de`, `conclut`, `objecte_a` are no longer extracted (`extract: false` in knowledge/schema.yaml; definitions kept).
- No These for the author's own theses. A These is ascribed to someone else or rejected by the author, and labelled with the words of the text.
- `porte_sur` may start from the passage: what the author says of a concept stays reachable.
- `illustre` targets a concept, a problem or someone else's thesis.
- A concept is linked only if a word of the passage names it.
- `porte_sur` when the passage says something of the concept, `mentionne` when it uses it to speak of something else; both reach a Discipline (science, metaphysics). Added on 2026-12-15 after the second review.
- Abstention is a normal result. Precision target 0.90; recall is measured, not a target; the automatic acceptance rate of 40% is no longer a criterion.
- Neighbouring passages are read to resolve anaphora; the quote stays inside the passage.

eval/s4/review.py checks what a script can: retired relations, words naming the concepts, verbatim theses and problems, theses without holder or critic.

## Alternatives

- Arguments extracted, then reviewed: rejected, the reconstruction itself is the interpretation.
- Normalised theses: rejected, even a correct summary is stated by no phrase of the text.

## Consequences

- The graph cannot answer "which theses does Bergson hold on X": it returns the passages and the agent words the theses.
- Amends dec-two-level-ontology-v1-core-and-history-of-thought.

2026-12-16: the principle stands, its details follow dec-ontology-v2-terms-and-affinity: `porte_sur` gives way to computed mentions, These to `attribue` on quoted words.
