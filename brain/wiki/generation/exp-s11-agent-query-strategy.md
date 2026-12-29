---
id: exp-s11-agent-query-strategy
type: experiment
title: 'Spike S11: how the agent restates and decomposes questions'
summary: 'Threshold met on the judgments of 2026-12-11 (nDCG@10 0.752 to about 0.85); not established on those of 2026-12-14.'
status: done
created: &id001 2026-12-09
updated: 2026-12-28
verified: unchecked
entities:
- brick-generation-harness
- brick-mcp-server
- stack-claude-code
- concept-question-set
sources:
- src-user-direction-on-the-query-strategy-spike
- src-zhou-2023-least-to-most
- src-user-direction-on-the-dissect-skill-draft
- src-user-direction-on-running-spike-s11
- src-user-direction-on-simplifying-the-dissect-skill
tests:
- dec-dissect-skill
- dec-raw-query
verdict: Threshold met; keep dec-dissect-skill and dec-raw-query. One pass of sub-questions, ranked by relevance
  before the answer, does as well as iterating and as C.
decides:
- dec-dissect-skill
---

## Question

The service searches a question as typed (dec-raw-query); restating it in Bergson's vocabulary and splitting it into sub-questions is the agent's work, in the dissect skill (dec-dissect-skill). Does it bring better passages, and does the gain come from the restatement, from the decomposition, or only from searching more?

## Protocol

The 40 questions of eval/questions.yaml. The skill is written without looking at their expected passages and is not tuned on them, otherwise the measure is circular.

Four variants, same agent and same MCP tools:

- A, raw: one search with the question as typed (the current baseline).
- B, one restatement: the agent writes one query in Bergson's vocabulary, one search.
- C, one decomposition: the agent writes sub-questions (from definitions to claims per work, src-zhou-2023-least-to-most), one search each, no further step.
- D, free: the agent follows the dissect skill, searches, reads, restates and searches again until it judges it has enough, capped at 8 search calls.

B and C isolate each move in one step; D is the real use.

What counts is the final set: each variant ends with the 10 passage ids the agent would cite, ranked. Recall@10 and work coverage are computed on that set, the same size for all, so that searching more does not win by itself. Also reported: recall of the union of every returned passage (what the agent saw), the gap between union and final set (good passages found then dropped), search calls, tokens and time, by question type.

Agent runs vary: two runs per variant, spread reported. Run with Claude Code against the trial MCP server (exp-s5-mcp) or after the call tracing of phase 4; every call logged.

Before S4, lookup_terms does not exist, so restatement relies on the agent's own knowledge of Bergson; B and D are run again once it exists.

Success threshold, agreed with the user on 2026-12-09: D gains at least 2 items on recall@10 of the final set over A, losing at most 1 elsewhere. Optional: blind judgement of answers by the user on 10 questions, D against A (q-judge-value-with-agent).

Prerequisite: a first .claude/skills/dissect/SKILL.md, drafted on 2026-12-09, to review with the user before the run.

Declared bias: the draft was written after seeing the text and the types of the 40 questions (and, by accident, the expected passages of Q001 and Q002). Its triage table matches the types (locate: exacte and image; define: terminologique; thesis: semantique; relation: relationnelle and multi_oeuvres); the row for other authors, close to sans_reponse, was dropped. Read the results by type with this in mind.

The skill ends with the path to each passage kept (raw question, restatement, sub-question, lead followed): use it to tell what each move brought to the final set.

The skill adapts to the tools present: log the list of MCP tools with every run, or two runs of D are not comparable.

Run setup, agreed with the user on 2026-12-10 (src-user-direction-on-running-spike-s11):

- A needs no agent: a script calls `search` with the question, k=10, once (it is deterministic).
- B, C and D: each question is a fresh `claude -p` session with Sonnet 5.5, started from an empty folder outside the repo, with no built-in tools and only the bergson MCP server, so that the agent cannot read eval/questions.yaml or the brain. Claude, who has seen the question set, does not play the agent. D gets the skill as a copy of SKILL.md in that folder and is started with `/dissect`.
- One shared MCP server over HTTP writes every call to a JSONL log, tagged with the run, in place of the phase 4 tracing.
- No blind judgement of answers: retrieval metrics only.
- Run before the tool docs task (task-retrieval-tool-docs-path-to-each-passage-and-seman).
- Runner: eval/scripts/run_s11.py; the report adds graded nDCG@10 and the share of expected passages found.

Ceiling, seen on 2026-12-10: the replay of 2026-12-07 already finds 35 of the 36 answerable questions in the top 10 (only Q009 missed), so D can gain at most 1 item of recall@10 over A and the threshold cannot be met as written. Revised threshold, agreed with the user on 2026-12-10 (criterion of phase 5): over A, D gains at least +0.05 nDCG@10, or improves the share of expected passages found on 2 more questions than it worsens it; in both cases it loses at most 1 question on recall@10. It replaces the recall@10 threshold of 2026-12-09.

Run state, 2026-12-11: A1, B1, B2, C1, C2 and D1 complete; D2 stopped after 28 of 40 questions and was resumed. C2/Q034 and Q035 had mixed the calls of an attempt cut short with those of the rerun (6 searches instead of 3): the runner now keeps only the calls made since the session started, and those two files were recomputed. The final-list parser required `Passages:` and missed the French `Passages :` (space before the colon): 13 runs of D1 and 11 of D2 had been scored as empty lists, none of B or C; the parser now accepts the space and every saved run's list was re-read from its stored answer. Agent working folders are now created before the parallel sessions start (they raced and stopped the D2 resume once). Log lines carry corpus_id from 2026-12-11 (task-corpus-id-in-the-retrieval-trace). Tool texts and skill unchanged for the whole spike (dec-retrieval-engine-reusable-for-the-whole-media-libr). The re-read of 2026-12-11 had not been saved: 24 D files still held an empty list, which first showed D losing 10 questions; the report now re-parses every stored answer.

Variant E, added 2026-12-11 (src-user-direction-on-simplifying-the-dissect-skill): the revised skill, one pass of sub-questions after the question as typed, at most 5 searches, no author named. One run, compared with A and, for non-regression, with D1 and D2. D now runs the first skill, frozen in eval/s11/dissect_v1.md. Variants F and G, added 2026-12-11 after E matched D but not C (same source): E keeps fewer of the expected passages it saw and ranks them lower, its list following the order of its answer. F is v2 stopped after the passage list (no answer); G is v2 with selection rules (own voice, one passage per work) separated from the ranking (how directly the passage alone answers) and the list written before the answer. v2 is frozen in eval/s11/dissect_v2.md; G is the repo's SKILL.md until the result. One run each, compared with C and E.

## Result

Report s11_agent_query_20261211T084604Z.md, 36 answerable questions, permutation tests not corrected.

- Threshold met by both runs of D: nDCG@10 0.752 (A) to 0.846 and 0.827 (+0.093, p = 0.005; +0.075, p = 0.023), recall@10 35 to 36 of 36 (Q009), none lost; passages found unchanged (5/5 and 2/4 better/worse).
- D brings no more than C: C1 and C2 reach 0.852 and 0.883 nDCG@10 with one step of sub-questions. The gain comes from decomposition, not from iterating; B (one restatement) gives +0.06 to +0.07, not significant.
- D drops nothing it found (union = final set on recall) and its two runs find the same questions, as do B and C.
- Cost: C and D both about 6 $ for 40 questions; D takes 37 s median against 24 s, and also writes the answer (A to C do not), so its tokens are not comparable.
- Revised skill, E1 (report s11_agent_query_20261211T091001Z.md): no regression against D. nDCG@10 0.844 (D1 0.846, D2 0.827; -0.002 and +0.017, p 0.94 and 0.13), recall 36/36, passages found 0.876 (3/1 and 4/0 better/worse), work coverage 1.00 against 0.90; threshold over A met (+0.092, p = 0.005).
- D already averaged 3.0 searches, E 3.2: the iteration was seldom used. E costs 7.82 $ against about 6 $, same median time (38 s); one run only.
- F and G (report s11_agent_query_20261211T182212Z.md, one run each): nDCG@10 0.870 and 0.867, against E 0.844 and C 0.852/0.883; recall 36/36, work coverage 1.00. Over E: +0.025 (p = 0.23) and +0.023 (p = 0.07); over C: within C's own spread.
- Writing the answer pulled E's ranking toward the order of its argument: without the answer (F), or with the list ranked by relevance and written first (G), the skill reaches C. Same order with the agent's provisional grades added (E 0.776, F 0.799, G 0.803, C 0.793/0.821). G keeps the answer: it is the skill.

2026-12-28, stored answers rescored with the judgments of 2026-12-14: A 0.840, B to G 0.73 to 0.80, but 32 to 50 % of the passages the agent cites were never judged and count as irrelevant. On judged passages alone, C to G reach 0.83 to 0.84, level with A. The gain is neither established nor refuted.
