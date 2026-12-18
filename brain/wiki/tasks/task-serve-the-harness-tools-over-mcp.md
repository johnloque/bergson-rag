---
id: task-serve-the-harness-tools-over-mcp
type: task
title: Serve the harness tools over MCP
summary: uses_by_work, lexical_field, cooccurrence and sort_uses, as four separate tools; the first and third are served, lexical_field is next.
status: doing
priority: p1
created: &id001 2026-12-17
updated: 2026-12-18
entities:
- brick-mcp-server
- stack-fasttext
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---


Prototypes: eval/s9/links.py (co-occurrence, G2 over sentences), eval/scripts/lexical_kinship.py (fields both ways, exp-s10-lexical-kinship). Co-occurrence in production: an inverted index from lemma to sentences built at ingestion (dec-cooccurrence-candidate-tool). BGE-M3 token vectors kept (exp-token-vectors-senses-of-a-word held): computed on demand for a term's occurrences, prototype eval/token_senses/run.py.

2026-12-18, p1 (src-user-direction-on-the-dissect-v4-run-on-c01): search alone missed three useful passages on C01: bergson_1896_MM_s4_p3, bergson_1907_EC_s3_p58, bergson_1932_2S_s4_p21. Once tools are served, rerun C01 and see whether they bring them back. The uses of a word by work tell a type 4 question which works to open.

2026-12-18: scope and gaps with the prototypes in dec-separate-harness-tools.

2026-12-18, order agreed with the user: uses_by_work, cooccurrence, the inventory of expressions (task-multi-word-terms-with-their-head-and-modifier-link), lexical_field, sort_uses. An expression such as élan vital counts as one term.

2026-12-18, uses_by_work served (src/lexicon/). On virtuel: 197 occurrences in 138 passages, all eight works, 6 ms, 6,300 characters (2,500 without leads; indented JSON, above the 4,000 aimed at). Passages are ranked by occurrences: of the three missed on C01, 2S_s4_p21 is first for possible; MM_s4_p3 (virtuel) comes 23rd of 33 and EC_s3_p58 (possible) 10th of 96 in their work, so they show only when the agent asks for more leads in one work.

2026-12-18, reading the C01 rerun: look first at whether the agent opens the works uses_by_work points to (Les Deux Sources above all), then at the three missed passages. Crossing virtuel and possible can bring back 2S_s4_p21 only: MM_s4_p3 has no possible, EC_s3_p58 no virtuel.

2026-12-18, cooccurrence served (src/lexicon/cooccurrence.py). On virtuel: 183 sentences, réel 52 (expected 5.2, G2 162.5), action 39 (87.7), actuel 14 (38.0), as in the throwaway script; 28 partners pass the thresholds; 19 ms, 6,800 characters. Sentences are 21,584, not 21,621: 37 hold no word. G2 within a work corrects for its subject: rire and comique have 52.3 over the corpus, -3.5 within Le Rire. work_ids sets the base of the count, so it ranks the partners proper to one work.

2026-12-18, inventory of expressions done (load() in src/lexicon/expressions.py); lexical_field is next.

2026-12-18, lexical_field takes over task-expose-the-grouping-of-words-around-a-concept-as-a: its concept mode groups the words; the clustering threshold (0.6 cosine distance) is not validated and S10 gave many single-word groups.
