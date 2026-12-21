---
id: exp-harness-against-dissect-v3
type: experiment
title: Harness against dissect v3
summary: Dissect v4 with the harness tools against v3 on C04, C03 and C08, judged blind by the user under
  a rule written before the runs.
status: done
created: &id001 2026-12-21
updated: *id001
verified: checked
verified_on: 2026-12-21
entities:
- brick-generation-harness
- brick-mcp-server
- ms-phase7-agent-harness
sources:
- src-user-direction-on-the-comparison-with-dissect-v3
tests:
- dec-separate-harness-tools
- dec-trace-format
decides:
- dec-keep-dissect-v4-for-its-trace
verdict: 'Undecided under the rule: one clear preference for v4 (C04), one slight for v3 (C03), one tie (C08). Trace judged
  suitable. v4 cites more (47 passages against 28) for 2.4 times the cost; lexical_field never called.'
---

## Question

On complex questions, does the harness (dissect v4 and the seven tools of `make mcp`) give the user a better answer than dissect v3 with search and read_span, and is its trace worth reading?

## Protocol

Rule, questions and success criterion agreed and written before the sessions: eval/harness/comparison_plan.md. One isolated `claude -p` session per question and version, claude-opus-5-5, effort medium, answers of 500 words at most, run by eval/scripts/run_harness.py on commit 7701762. Pairs read blind, then one trace drawn by lot (C08), then the key. Sessions, pages, key, edits and preferences in data/harness/, outside git.

## Result

| | C04 v3 | C04 v4 | C03 v3 | C03 v4 | C08 v3 | C08 v4 |
|---|---|---|---|---|---|---|
| Preference | | clear | slight | | tie | tie |
| Queries | 5 | 23 | 5 | 17 | 5 | 7 |
| Passages cited in the answer | 10 | 16 | 8 | 15 | 10 | 16 |
| Works cited | 4 | 7 | 3 | 7 | 5 | 5 |
| Time | 42 s | 233 s | 36 s | 139 s | 41 s | 125 s |
| Cost | 0.57 $ | 1.46 $ | 0.50 $ | 1.23 $ | 0.52 $ | 1.09 $ |

- Success asked for v4 preferred on two questions of three: not met. Failure asked the same of v3: not met either. The other conditions hold: three traces closed by a natural stop, every quote exact, no clear preference for v3, no fault named in the trace.
- First real run of the checks of 2026-12-21: no tool answer cut; every refused write or search was taken up again and the trace closed.
- Of the 27 passages cited by v4 alone, v3 had never seen 18. More passages do not make a better page: on C03 v4 cites 15 against 8 and v3 was preferred. The user's reasons on C04 and C03 are structure and clarity (task-make-the-final-answer-of-dissect-v4-clearer).
- sort_uses called on C04 (twice, durée) and C03 (once, image, La Pensée et le mouvant only); on C04 it did not separate the two books and the answer gave this as a hint only. uses_by_work on C04 and C08, cooccurrence on C04. lexical_field never, though the table of types names it for the type 3, 4, 5 and 6 questions of C03 and C04.
- Seen in the traces: many queries are close to a sentence of the passage sought, before it was read (C04, « le temps écoulé est un gain pour l'être vivant »); two `raises` at most per trace, no `reshapes`.

## Limits

Three questions, one session each: this orients a choice, it proves no difference. Tools and loop change together. Blinding imperfect: five phrases that told the method were removed by hand, all from v4 pages, one of them a whole remark on sort_uses (C04). The script's two flags on quotes (C04 v3) were false alarms: words in quotation marks that did not quote the passage named after them.
