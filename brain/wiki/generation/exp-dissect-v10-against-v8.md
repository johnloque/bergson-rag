---
id: exp-dissect-v10-against-v8
type: experiment
title: Dissect v10 against v8
summary: 'Each question says what its answer decides for the one above (v10): answers as good, but the
  stakes are artificial and the C09 tree of v8 is preferred.'
status: done
created: &id001 2026-12-27
updated: *id001
verified: checked
verified_on: 2026-12-27
entities:
- brick-generation-harness
- ms-phase7-agent-harness
sources:
- src-user-direction-on-where-each-sub-question-comes-fr
decides:
- dec-every-sub-question-says-what-it-starts-from
verdict: 'Fails on two points of four: v8 tree slightly preferred on C09, stakes judged artificial by the user. v10 not kept, v8 stays in use.'
---

## Question

Do the questions follow better from one another when each one must say, before any call, what its answer decides for the one above it?

## Protocol

Criterion in task-make-the-questions-of-the-tree-follow-from-one-ano, written before the runs. v10 is v8 plus two additions worded by the user. Opus 5.6, C09 and C06, one v10 session each, against the v8 sessions already there. Trees shown blind and alone first, then the answers blind under letters drawn again, then the stakes. Every preference recorded before the key was opened. 2.98 $.

## Result

| | C09 v8 | C09 v10 | C06 v8 | C06 v10 |
|---|---|---|---|---|
| Tree preferred | slight | | | yes |
| Sub-questions | 6 | 6 | 7 | 9 |
| Passages / works cited | 11 / 3 | 12 / 3 | 13 / 4 | 14 / 5 |
| Time, cost | 200 s, 1.40 $ | 214 s, 1.32 $ | 181 s, 1.37 $ | 255 s, 1.66 $ |

1. True stakes: fails. The agent first counted 12 true in 15, checking only that both outcomes were still open and led to different answers. The user, on the four drawn by lot (C09 q1 and q4, C06 q2 and q8), finds that the « if... if... » do not fully make sense: the premises are not A against non-A but strong assumptions, and what is drawn from them does not follow. Read again, all four have the fault: lived and non-spatial are not contraries (C09 q1); that the Essai knows a substitution does not make it the source of 1922 (C09 q4, the only real A or non-A); a third possibility exists, met by the inquiry itself (C06 q2); both causes may hold, or a metaphysics (C06 q8).
2. Stakes that serve: 13 in 15, counted by the agent, not checked by the user. Passes.
3. Questions that follow better: fails. v8 slightly preferred on C09, v10 preferred on C06; the criterion wanted v8 never preferred.
4. Answers as good: passes. The user finds both very good on both questions, neither clearly worse. Every quote is exact; the one reported by run_harness.py is a word quoted again from the passage cited just before.

Warning sign present: of 15 last verdicts, 7 confirmed, 8 partly, none refuted.

## Consequences

v10 is not kept; it stays in eval/harness/dissect_v10.md. Asking for the possible answers before reading makes the agent build dilemmas, as the two readings of v9 did (exp-dissect-v9-against-v8). What a question brings to the one above is better said after the reading, which v8 already asks. The user stops the changes to the questions here; what remains is lim-some-questions-of-the-tree-follow-loosely.

## Limits

Two questions, one session each: a sign, not a proof; the preference on C06 may be chance. The user had already read the v8 answers, recognised one answer on C09 (B, which was v10) and perhaps one on C06 (B, v8).
