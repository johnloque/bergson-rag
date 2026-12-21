---
id: exp-dissect-v5-against-v4
type: experiment
title: Dissect v5 against v4
summary: Dissect v5 (problem first, astonishment reported) against v4 on C07 and C05, judged blind by the user
  under a rule written before the runs.
status: done
created: 2026-12-21
updated: 2026-12-21
verified: checked
verified_on: 2026-12-21
entities:
- brick-generation-harness
- brick-mcp-server
- ms-phase7-agent-harness
sources:
- src-user-direction-on-a-more-philosophical-dissect
- src-user-direction-on-the-two-modes-of-lexical-field
tests:
- dec-more-philosophical-dissect
- dec-trace-format
decides:
- dec-more-philosophical-dissect
verdict: 'v5 adopted under the rule: preferred slightly on both questions, traces closed, quotes exact, reports judged to steer
  the inquiry. Weak point: the reports never changed the tree.'
---

## Protocol

eval/harness/comparison_plan_v5.md, written before the sessions, on commit 9499929; v4 on the server of 2ebe653. One session per question and version. Three mentions of the counter-check removed by hand.

## Result

| | C07 v4 | C07 v5 | C05 v4 | C05 v5 |
|---|---|---|---|---|
| Preference | | slight | | slight |
| Queries | 13 | 12 | 18 | 7 |
| Passages read / cited | 60 / 14 | 51 / 13 | 66 / 11 | 37 / 12 |
| Works cited | 6 | 4 | 5 | 4 |
| lexical_field, term / concept | 0 | 3 / 2 | 0 | 2 / 1 |
| Questions opened by a reading / reshaped | 2 / 0 | 0 / 0 | 1 / 0 | 0 / 0 |
| Time | 141 s | 134 s | 197 s | 144 s |
| Cost | 1.09 $ | 1.13 $ | 1.48 $ | 1.09 $ |

- User's reason, both times: more philosophical, notably a better statement of the problem. On the trace drawn (C07): the reports seem to steer the inquiry.
- Every question has its expectation; no work on the first level; two reports per trace. Runs of the texts in the queries: 5 of 19 for v5, 18 of 25 for v4.
- The one quote flagged (C07 v5, « en vue de l'action ») is a false alarm: words taken up again from the quote before it.
- lexical_field: what it brought is not established. The script's count (11 cited passages on C07, 2 on C05) is an upper bound swollen by common words; v4 cited 6 of those 11 without the tool.

## Weak points of the reports (the assistant's reading of both traces)

- The first one helps to state the problem (C07: instrument of what, condition of what), but recalls the expectation wrongly: "instrument without reservation", when `expects` said instrument and obstacle at once.
- The last one is written after all the reading, in the same call as the answers: it cannot steer anything. Two levels were read without a report between them.
- C07: it names a surprise (matter also makes individuals distinct), says that it opens no other difficulty, and the answer then ends on that very difficulty.
- Expectations are close to the known answer, so hardly deniable: they come from the model's memory, and those of the tree from the first reading too.

## Limits

Two questions, one session each. Blinding weak: the user knew the plan of answer asked of v5.
