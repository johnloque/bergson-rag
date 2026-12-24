---
id: exp-s9-graph-queries
type: experiment
title: 'Spike S9: structured graph queries by the agent'
summary: 'Done: on C02 and C10, three repeats, neither the v2 graph nor co-occurrence beat search alone on the features
  looked at.'
status: done
tests:
- stack-ladybugdb
- brick-graph-channel
created: &id001 2026-12-08
updated: 2026-12-17
verified: checked
verified_on: 2026-12-17
entities:
- brick-graph-channel
- brick-ontology-graph
- stack-ladybugdb
- stack-claude-code
- concept-ppr
sources:
- src-user-direction-on-graph-queries
- src-spike-s1-measurements
- src-user-direction-on-ending-line-by-line-review
- src-user-direction-on-the-agent-harness-as-a-doctoral
verdict: 'Rule not met (3 of 3 for the graph, 1 of 3 at most elsewhere): no larger extraction; co-occurrence kept as a
  candidate; the graph is built at query time.'
decides:
- dec-cooccurrence-candidate-tool
- dec-query-time-reasoning-graph
---

## Question

On complex research questions, does an agent with a graph bring better splitting, groups and links than search alone? Three conditions: search alone; search plus co-occurrence (no LLM); search plus the v2 graph (dec-ontology-v2-terms-and-affinity), extracted only on the passages the questions need.

## Protocol

Ten questions frozen in eval/s9/questions.yaml (expected axes, written by the user, only in questions_draft.md, read after judging). Pool of 40 passages per question (118 distinct) from search and co-occurrence: both link tools are limited to it, so the discovery of passages is not tested. Two independent extractions per question; found by both with a cue is attested. One sub-agent per question and condition, same dissect skill, 5 searches and 10 `links` calls. A sub-agent blind to the condition checks every group against its passages. Scripts and prompts in eval/s9/.

## Pilot, 2026-12-16 (C01, C02, C10)

- Extraction agreement 0.80, 0.77, 0.74; 888 lines, 432 attested. Schema limits: a confusion the author denounces is coded `difference`; a short equation fits both `identite` and `definition`.
- User's blind preferences (eval/s9/user_verdicts.yaml): C01 split, co-occurrence for splitting and answer, graph for groups; C02 slight for co-occurrence; C10 clear for the graph, whose page shares 10 of 12 passages with search alone. Blinding weakened for C01.
- Automatic check: claims right 34/34, 33/35, 33/34, none wrong; all quotes verbatim.
- Co-occurrence ranked partners by raw frequency, a handicap fixed before the rerun.

## Rerun of C02 and C10, 2026-12-16

Plan and rule written before: eval/s9/rerun_plan.md. Three answers per question and condition (18), same pool and graph. Both tools take one to six words; co-occurrence ranks partners by G2 over the 21,621 sentences (at least 3 shared). Two blind raters, in full agreement:

| Feature | Search alone | Co-occurrence | Graph |
|---|---|---|---|
| C02: freedom is a fact, only its problem is false | 2 of 3 | 1 of 3 | 2 of 3 |
| C10: splitting that crosses the three notions | 0 of 3 | 1 of 3 | 1 of 3 |

- The pilot's differences are within the variation between repeats. `links` led to a passage search did not return in 1 of 6 pages (co-occurrence) and 3 of 6 (graph), one passage each time.
- Limits: two questions, three repeats, features chosen from the pilot; discovery not tested; the model may know these passages; one-shot pages, not a dialogue.

## Decision, 2026-12-17

Agreed with the user: no larger extraction (dec-cooccurrence-candidate-tool). Their aim is the preliminary work of a doctoral student, where the graph traces the agent's reasoning, built at query time, without PPR (dec-query-time-reasoning-graph).
