---
id: dec-keep-dissect-v4-for-its-trace
type: decision
title: Keep dissect v4 for its trace
summary: v4 stays the project's skill for its trace and coverage, not for better answers; v3 stays frozen
  as the point of comparison.
status: active
decided_on: 2026-12-21
created: &id001 2026-12-21
updated: *id001
verified: checked
verified_on: 2026-12-21
entities:
- brick-generation-harness
- ms-phase7-agent-harness
sources:
- src-user-direction-on-the-comparison-with-dissect-v3
rejected_options:
- going back to v3 (cheaper and as well liked on two questions of three, but its reasoning cannot be read again)
---

## Context

exp-harness-against-dissect-v3 is undecided: v4 did not win on the answers. The rule left the choice to the user in that case.

## Choice

Decided by the user: v4 (.claude/skills/dissect/SKILL.md) stays the project's skill. The reason is the trace, which can be read again, and the coverage, not better answers. It costs about 0.75 $ and two minutes more per question.

## Consequences

- v3 stays frozen in eval/harness/dissect_v3.md; a change of v4 can be compared again with eval/scripts/run_harness.py.
- Next on the skill: the final answer (task-make-the-final-answer-of-dissect-v4-clearer) and the use of lexical_field (task-try-lexical-field-and-sort-uses-on-a-question-that).
