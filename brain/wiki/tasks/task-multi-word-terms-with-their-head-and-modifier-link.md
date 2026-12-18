---
id: task-multi-word-terms-with-their-head-and-modifier-link
type: task
title: Multi-word terms with their head and modifier links
summary: POS patterns on lemmas, G2 and C-value; each expression linked to its head word and its modifier
  by a computed relation, never evidence.
status: todo
priority: p1
created: &id001 2026-12-17
updated: 2026-12-18
entities:
- brick-ontology-graph
- stack-spacy
- ms-phase6-ontology
milestone:
- ms-phase6-ontology
---


Agreed with the user on 2026-12-17 (src-user-direction-on-the-roadmap-after-s9), replacing GLiNER (exp-gliner-term-spotting).

- Candidates: noun + adjective (élan vital, mémoire pure), noun + de + noun, adjective + noun (libre arbitre), on the spaCy lemmas.
- Ranked by G2 with a minimum count; C-value lowers a candidate that mostly occurs inside a longer one.
- Two computed links per expression: to its head word (mémoire pure to mémoire; often names one of its senses) and to its modifier (pur gathers perception, mémoire, souvenir, durée). They share a form, not a meaning: never `affinite`, never evidence; the agent judges.
- First use: lexical_field, which marks the author's Termes. The user glances at the top 50.
- Computed once at ingestion; at query time matched in the query and the passages returned (dec-term-inventory-matched-at-query-time).

2026-12-18, raised to p1 by the user: built between cooccurrence and lexical_field (task-serve-the-harness-tools-over-mcp). uses_by_work, cooccurrence and sort_uses accept an expression the agent gives, by consecutive lemmas, without waiting for this inventory. Why it matters, passages holding both words against passages holding the expression: souvenir pur 60 / 25, mémoire pure 52 / 11, élan vital 21 / 11. fastText has no vector for an expression; the mean of élan and vital gives essentiel, fondamental, dynamisme.
