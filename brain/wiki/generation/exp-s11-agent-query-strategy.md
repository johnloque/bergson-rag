---
id: exp-s11-agent-query-strategy
type: experiment
title: 'Spike S11: how the agent restates and decomposes questions'
summary: 'Raw question, one restatement, or the dissect skill iterating under a budget: which brings the
  better final set of passages?'
status: planned
created: &id001 2026-12-09
updated: 2026-12-09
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
tests:
- dec-dissect-skill
- dec-raw-query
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

## Result

Planned.
