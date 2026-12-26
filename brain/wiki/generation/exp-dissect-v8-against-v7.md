---
id: exp-dissect-v8-against-v7
type: experiment
title: Dissect v8 against v7
summary: Dissect v8 (each sub-question names what it starts from) against v7 on C09 and the great cavalcade,
  judged blind by the user.
status: done
created: &id001 2026-12-27
updated: *id001
verified: checked
verified_on: 2026-12-27
entities:
- brick-generation-harness
- brick-mcp-server
- ms-phase7-agent-harness
sources:
- src-user-direction-on-where-each-sub-question-comes-fr
tests:
- dec-every-sub-question-says-what-it-starts-from
decides:
- dec-every-sub-question-says-what-it-starts-from
verdict: 'Answers slightly preferred to those of v7 on both questions; but the questions themselves hardly change, so the
  trial fails on that criterion.'
---

## Question

Does naming a starting point change the questions, or only their label, and are the answers as good?

## Protocol

Criterion in task-make-the-questions-of-the-tree-follow-from-one-ano, written before the runs. Opus 5.6, one session each, server of commit f4ed9dc. The great cavalcade was compared with the answer first given in the chat (t-20261225-4b8577b5), hence run without the limit of 500 words. Preferences given before the key was opened.

## Result

| | C09 v7 | C09 v8 | Cavalcade v7 | Cavalcade v8 |
|---|---|---|---|---|
| Preference | | slight | | slight |
| Sub-questions | 10 | 6 | 4 | 4 |
| Passages / works cited | 16 / 4 | 11 / 3 | 8 / 2 | 8 / 2 |
| Time | 184 s | 200 s | not taken | 132 s |
| Cost | 1.36 $ | 1.40 $ | not taken | 0.87 $ |

- Questions, C09: three of the usual four come back (real or fictitious, measured time, fiction from space); the one on time outside consciousness is gone, with its five questions by work. Failed: at least two had to go. Nearly all could still be asked without their starting point.
- Cavalcade: the same subjects (unity of the living, place of man, death); its four questions all start from the passage of the image.
- Starting points: nine passages, one conclusion, no tool result. No sub-question searched before its parent. The tree is smaller on C09.
- Every quote with an id is exact in both v8 answers. The API refused neither session.
- C09 v8 cites one work less (1907).
- Cavalcade v8 recorded only the first two paragraphs of its page, with one inexact quote without id. The blind page came from the whole final message, so the preference stands (dec-trace-format, 2026-12-27).

## Limits

Two questions, one session each: a sign, not a proof. The user gave no reason, and already knew the old answer on the cavalcade. The model probably has these questions in mind before reading: not tested.
