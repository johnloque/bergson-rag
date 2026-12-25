---
id: task-compare-the-harness-with-dissect-v3
type: task
title: Compare the harness with dissect v3
summary: A few complex questions, rule set before the run; the user judges trace and answer blind, without
  line-by-line review.
status: done
done_on: 2026-12-21
depends_on:
- task-serve-the-harness-tools-over-mcp
- task-keep-large-search-answers-readable-in-claude-code
priority: p1
created: &id001 2026-12-17
updated: 2026-12-21
entities:
- brick-generation-harness
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---


As in S9 (exp-s9-graph-queries): rule written before the run, blind order, a few pages only (dec-no-more-line-by-line-review-by-the-user). Judge the trace as well as the answer; dissect v3 is exp-s11-agent-query-strategy's skill.

2026-12-18: waits for the other tools, since search alone did not suffice on C01. v3 is frozen in eval/harness/dissect_v3.md.

2026-12-19: waits for large search answers to reach the agent whole (exp-c01-rerun-with-the-harness-tools).

2026-12-21: large answers fixed. The rules added that day (dec-trace-format) are not yet tried on a real run: the comparison will be the first one.

2026-12-21, rule agreed with the user: a harness run whose trace is not closed (`stop` empty) counts as failed; the script that launches the runs checks it. It does not apply to v3, which writes no trace.

2026-12-21, done: exp-harness-against-dissect-v3 (undecided), dec-keep-dissect-v4-for-its-trace.
