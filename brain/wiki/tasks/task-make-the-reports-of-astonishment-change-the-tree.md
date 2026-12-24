---
id: task-make-the-reports-of-astonishment-change-the-tree
type: task
title: Make the reports of astonishment change the tree
summary: 'In both v5 traces the last report comes after all the reading, and no question was opened or
  reshaped; how: to agree with the user.'
status: doing
priority: p1
created: &id001 2026-12-21
updated: 2026-12-24
entities:
- brick-generation-harness
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---

From exp-dissect-v5-against-v4, section on the weak points of the reports. C09 is the last question not used.

2026-12-22, agreed with the user and written in the skill: a report once the passages found for a question, or a group of sibling questions, are read, before the next level; it starts from the expectations as written; a surprise left unsettled becomes a question; the answer to q0 waits for a call after the last report. Check on C09: eval/harness/comparison_plan_v5.md.

2026-12-22, blocked: every dissect session with claude-opus-5-5 is refused by the API before any tool call ("safeguards flagged", reasoning_extraction): v3, v4 and v5 alike, on C07 as on C09, with Claude Code 2.1.355 and 2.1.353, and with claude-sonnet-5-5 too. The same skills passed on 2026-12-21; a trivial skill and a plain question still pass. Likely a false positive of a classifier changed on the server side; the user is to report it with req_011CiGaA4nduHUCTVdtZRRjE and req_011CiGdfFykLpPUVcFANQTLN. C09 not consumed; incidents in data/harness/sessions/.

2026-12-22, support answered: the wording is blamed; see task-reword-dissect-past-the-reasoning-extraction-refusal.

2026-12-24, unblocked: C09 will run v6 on Opus 5.6, same rule (eval/harness/comparison_plan_v5.md).
