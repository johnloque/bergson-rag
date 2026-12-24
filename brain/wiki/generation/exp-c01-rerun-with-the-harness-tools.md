---
id: exp-c01-rerun-with-the-harness-tools
type: experiment
title: C01 rerun with the harness tools
summary: 'Isolated dissect v4 run on C01: do the four tools open the works left out and bring back the
  three missed passages?'
status: done
created: &id001 2026-12-19
updated: *id001
verified: checked
verified_on: 2026-12-19
entities:
- brick-generation-harness
- brick-mcp-server
- ms-phase7-agent-harness
sources:
- src-user-direction-on-the-dissect-v4-run-on-c01
tests:
- dec-separate-harness-tools
decides:
- dec-separate-harness-tools
verdict: 'The three missed passages are cited and Les Deux Sources opened; one of the three is due to uses_by_work, two to search limited to one work. lexical_field and sort_uses never called; two searches of four queries cut by Claude Code.'
---

## Question

With uses_by_work, cooccurrence, lexical_field and sort_uses served, does the agent open the works the first run left out (Les Deux Sources first), and do bergson_1896_MM_s4_p3, bergson_1907_EC_s3_p58 and bergson_1932_2S_s4_p21 come back? First real run of two rules: one child per work (type 4), every returned passage used or set aside.

## Protocol

One run, 2026-12-19, commit 1927bc6, server started by `make mcp`. `claude -p "/dissect <question of t-20261217-99b78e13, word for word>"` (2.1.353) from an empty folder holding only a copy of the skill and an MCP file; claude-opus-5-5, effort medium, no built-in tool, the seven bergson tools, project settings only. Trace t-20261219-43d3d462 in data/traces/, transcript in data/mcp/c01_rerun.jsonl, both outside git.

The comparison is indicative: the first run was played by a session that had read brain/ and the C01 tree (eval/harness/typology_trees.md), before the v4 skill was written. Tools, rules and isolation change together. The server's tool descriptions use virtuel as an example.

## Result

- 10 searches against 7, uses_by_work 5 times, cooccurrence once; natural stop; 132 s, 1.45 $. 53 passages returned by search (56), 33 cited (20), 15 in common; 7 works cited (5), Les Deux Sources and the Essai added; 7 relations (17).
- Missed passages, all cited: 2S_s4_p21 was the first lead of uses_by_work on possible; MM_s4_p3 and EC_s3_p58 came from a search limited to their work.
- lexical_field and sort_uses were not called: nothing learnt on them. The skill may play a part, since a question on one precise word starts at uses_by_work.
- One child per work, followed in part: Durée et simultanéité and Les Deux Sources share one, the Essai has none (read by the counter-check), Le Rire (one occurrence of virtuel) is left out without a word.
- Every returned passage used or set aside, but in bulk: six reasons for 30 passages, one of them for 12.
- The loop by level was not followed: one level, the 15 moves in a single last write_trace, no question raised by a reading.
- Answer: same conclusion (no stable distinction of vocabulary); it adds the instinct virtuel of 1932, the tendency described anew between 1907 and 1932, and the criticism of the possible already in the Essai. Every quote given with its id was found in the text read. One reading to check: EC_s6_p23 (the possible as a pure idea) comes from an analysis of negation, and the answer makes it a general thesis.
- Claude Code replaced both searches of four queries (56.9 KB each) by a 2 KB preview and a file the agent could not open. It made up for it with 54 read_span; one passage used, MM_s6_p16, was seen only in the preview (task-keep-large-search-answers-readable-in-claude-code).
