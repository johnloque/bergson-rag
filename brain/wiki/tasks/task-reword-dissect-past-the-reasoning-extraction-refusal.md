---
id: task-reword-dissect-past-the-reasoning-extraction-refusal
type: task
title: Reword dissect past the reasoning_extraction refusal
summary: 'Support blames the wording about expectations, astonishment and the trace of reasoning; reword them as hypotheses
  on the texts, probe, then rename in code.'
status: done
done_on: 2026-12-24
priority: p1
created: &id001 2026-12-22
updated: 2026-12-24
entities:
- brick-generation-harness
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---

Blocks task-make-the-reports-of-astonishment-change-the-tree (C09 not run).

2026-12-22, Anthropic support's answer: reasoning_extraction flags instructions to write out the model's thinking or reasoning. It points at "say what you expect before reading and what astonishes you after", the `expects` field, the report of astonishment, and the trace that records "your own moves" and the expected against what the texts showed. Advice: keep in the record only sub-questions, quotes and findings; or try another model. Refused requests are billed.

That explanation does not cover everything: v3 was refused too, and it has no trace, no `expects`, no astonishment. Other suspects, not tested: the MCP server instructions loaded in every session ("To keep the trace of a reasoning, open it with write_trace", "let what surprises you raise the next question"), or a combination with the question.

Proposed to the user, not yet agreed: keep the design, change the words. Frame expectations and surprises as hypotheses about the texts put to the test, not as states of the model's mind.
- "keeps the trace of your reasoning… your own moves" (SKILL.md, `write_trace` docstring, server instructions) becomes "record of the inquiry: the question tree, the relations the passages state, the moves of the inquiry".
- `expects` becomes a hypothesis: what the texts should say and what would refute it.
- The report of astonishment becomes a test: which hypothesis is refuted, by which passage, what the passages show that was not foreseen.

Steps:
1. Probe with a scratch copy of the skill only, using a probe script that kills the session at the first tool call: reworded v5 on C07 and C09; v3 on C07; current v5 with reworded server instructions. That is 4 probes at a few cents each.
2. If it passes, rename the field and move kind in src/trace/model.py, service.py, src/mcp_server/main.py, the tests, eval/scripts/run_harness.py (TELLS, trace_page) and the brain notes. Show everything before committing.
3. Then the C09 session (eval/harness/comparison_plan_v5.md).

2026-12-24, probes (session killed at its first tool call; one run each, so later calls are not covered; Claude Code 2.1.358):

| Skill and server | Question | Opus 5.5 | Opus 5.6 |
|---|---|---|---|
| v5 unchanged | C07 | refused | passes |
| v3 unchanged | C07 | not run | passes |
| reworded skill, tool descriptions and server instructions | C07 | passes | passes |
| reworded, same | C09 | not run | passes |

The rewording changes what is asked, not only the words: a `hypothesis` about the texts and a `test` move resting on passages replace `expects` and `astonishment`. Skill and server were changed together: which one mattered is not known.

2026-12-24, done: astonishment brought back, about the texts (dec-reports-on-the-texts-not-on-the-agent). Probed again: the copy passes on C07 and C09 with Opus 5.5 and on C07 with 5.6; once in the repository, the skill and server pass on C07 with both. First tool call only: C09 will be the first whole session.
