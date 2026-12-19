---
id: task-serve-the-harness-tools-over-mcp
type: task
title: Serve the harness tools over MCP
summary: uses_by_work, lexical_field, cooccurrence and sort_uses, as four separate tools, all served, with lighter calls; C01 rerun with them.
status: done
done_on: 2026-12-19
priority: p1
created: &id001 2026-12-17
updated: 2026-12-19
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

2026-12-18, lexical_field coded (src/lexicon/field.py, vectors.py; scripts/build_vectors.py), agreed by the user. S10 found again: the prototype's report run on the new vectors is the same; virtuel 0.64 to 0.42 and possible 0.71 to 0.51 over 50 neighbours; potentialité gives potentiel and possibilité; chimériquement has no vector. Differences with S10: the concept is counted with its family (virtuel 138 passages instead of 96, possible 377 instead of 346), totals count every part of speech, expected counts are standardized by work. Of the words judged in S10, dépôt, the only incongruous one, comes from a single passage: the tool flags such words. 1,100 characters in mode term, 3,000 in mode concept.

2026-12-18, next: sort_uses; then several queries per search, no repeated text, compact answers for every tool (lexical_field already answers without indentation nor empty fields), an HTTP server kept running; only then C01.

2026-12-18, reading the C01 rerun for lexical_field: does a word of its lists raise a question the agent would not have asked, and open a passage that counts in the answer? Around virtuel, obligation comes first (63 occurrences, 20.3 expected, 11 passages). Groups are not tuned before that test.

2026-12-18, sort_uses coded (src/lexicon/groups.py, DenseEmbedder.token_vectors), figures in docs/components/architecture.md. Landmarks found again: possible 206 / 107 at 0.103, the same cut as the prototype; virtuel 97 / 36 at 0.14, corrected 41 / 37 / 28 / 27 at 0.052. Possible has the number bias too, in part: 57 of 71 plurals in the group of set phrases, with 50 singulars; corrected, 204 / 109 and no link with the form.

2026-12-18, reading the C01 rerun for sort_uses: does the agent name the groups from the contexts, use the correction when they follow the form, and draw a question from them, or does it take the cut for a list of senses?

2026-12-19, several queries per search coded (rules in dec-trace-format). Measured over HTTP on the C01 queries, k=10: c2 to c5 together 7.7 to 8.4 s and 72,697 characters for 34 passages, against 7.8 s and 85,901 characters for 40 apart; c6 and c7, 51,431 characters against 56,167. Rankings identical to separate calls and to the C01 trace. No time is saved by the server, only repeats and round trips. Next: no repeated text for a passage an earlier call returned.

2026-12-19, no repeated text coded (rules in dec-trace-format). Measured over HTTP on the C01 queries, k=10, in three calls: 7 texts of 63 left out, 136,840 characters against 149,624 (-9 %; about -17 % expected with seven separate calls); 15 to 16 s in all, rankings identical to the C01 trace; read_span gives a text again in 25 ms. Next: compact answers for every tool.

2026-12-19, compact answers for every tool coded, agreed with the user: JSON without indentation, nothing else left out but `call_id` without a trace, since null, zero or empty values tell something (g2, absent_from, truncated). Over HTTP: the three C01 searches 130,978 characters against 136,840 (-4 %, about 85 % is passage text), uses_by_work on virtuel 4,471 against 6,299, cooccurrence 4,235 against 6,842, write_trace with its unaccounted passages 1,560 against 1,923; rankings and time unchanged. To go further on search would take fewer or shorter passages: not before the C01 rerun. Not checked: whether Claude Code gives the model the text or the structured version. Next: HTTP server kept running.

2026-12-19, HTTP server kept running, agreed with the user: `make mcp` and `make mcp-stop` (scripts/serve_mcp.py), started by hand rather than at login since it holds 6.3 GB of 16 (7.5 at most during sort_uses), with no automatic stop; `.mcp.json` registers it for this project, to approve once in Claude Code. Ready in about 20 s. Two clients at once: 2.3 and 5.7 s, searches pass one at a time.

2026-12-19, checked with `claude -p` (2.1.353): the model gets the structured version, compacted by Claude Code itself (6.0 arrives as 6). So removing the indentation saves nothing there, only for clients that read the text; text_in does save. Next: rerun C01 in a fresh conversation.

2026-12-19, closed: C01 rerun in an isolated session (exp-c01-rerun-with-the-harness-tools). The three missed passages are cited; lexical_field and sort_uses were not called (task-try-lexical-field-and-sort-uses-on-a-question-that).
