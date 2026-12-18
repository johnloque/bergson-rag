---
id: task-multi-word-terms-with-their-head-and-modifier-link
type: task
title: Multi-word terms with their head and modifier links
summary: POS patterns on lemmas, G2 and C-value; each expression linked to its head word and its modifier
  by a computed relation, never evidence.
status: done
done_on: 2026-12-18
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

2026-12-18, inventory built by scripts/build_lexicon.py (src/lexicon/expressions.py): 837 expressions, 590 noun + adjective, 179 noun + de + noun, 68 adjective + noun. Minimum count 5, G2 >= 10.8 among pairs of the same pattern, C-value >= 5 (containers: sequences of three content words). Adjectives that only point or count (autre, même, premier) are excluded. Missing: de + article (théorie de la relativité 109, théorie de la connaissance 21; 86 candidates at 5 occurrences or more) and corps vivant (23), whose vivant spaCy lemmatises as vivre. Durée pure (16) and pure durée (17) stay two entries. To do: the user's glance at the top 50, and the two gaps.

2026-12-18, the user saw the top 50 and asked to fill both gaps: noun + de + article + noun added (65), and vivant read as a verb (181 times, under ten true participles) corrected to the adjective in src/lexicon/build.py, with être before it as a noun. 901 expressions; être vivant 142 (2nd by G2), théorie de la relativité 109 (4th), corps vivant 36. In the index vivre falls from 430 to 255 occurrences; the landmarks on virtuel do not move.
